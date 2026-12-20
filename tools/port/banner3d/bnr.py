"""A HOME Menu banner file (.bnr, a CBMD) from a CGFX and a sound, in plain
Python: the CBMD header, the CGFX LZ11-compressed at 0x88, then the sound as
a 3DS BCWAV (stereo DSP-ADPCM by default, matching retail 3DS HOME Menu
banners and staying well within the HOME Menu's compact banner sound buffer).

    bnr.banner(cgfx_bytes, samples=None, rate=22050) -> bytes
    (samples: 16-bit mono list[int] or stereo (left, right) tuple; None: brief
    silence)"""
import math
import struct
import wave

MAX_CHIME_SECONDS = 3.0
BANNER_AUDIO_RATE = 22050

# 8 well-conditioned Nintendo 3DS DSP-ADPCM 2nd-order LPC filter coefficient
# pairs (signed Q11 fixed-point, 2048 == 1.0), covering flat/PCM, 1st-order
# low-pass, smooth resonant orchestral tones, and transients (~34.5 dB SNR).
DEFAULT_DSP_COEFS = (
    (0, 0),
    (1024, 0),
    (1792, 0),
    (2048, 0),
    (2816, -1024),
    (3456, -1536),
    (3712, -1792),
    (2304, -512),
)


def _read_wav_raw(path, max_seconds=MAX_CHIME_SECONDS):
    """Read a 16-bit PCM WAV file as (channels_list, sample_rate)."""
    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        width = wf.getsampwidth()
        rate = wf.getframerate()
        nframes = wf.getnframes()
        comptype = wf.getcomptype()
        if comptype != "NONE":
            raise ValueError(f"unsupported compressed WAV ({comptype}): {path}")
        if width != 2:
            raise ValueError(f"banner WAV must be 16-bit PCM (got {width * 8}-bit): {path}")
        if channels not in (1, 2):
            raise ValueError(f"banner WAV must be mono or stereo (got {channels} channels): {path}")
        if rate <= 0 or nframes <= 0:
            raise ValueError(f"banner WAV has invalid rate/length: {path}")
        if nframes / rate > max_seconds + 1e-6:
            raise ValueError(f"banner WAV exceeds {max_seconds:.1f}s HOME Menu limit: {path}")
        raw = wf.readframes(nframes)
    unpacked = struct.unpack(f"<{nframes * channels}h", raw)
    if channels == 1:
        return [list(unpacked)], rate
    left = [unpacked[i] for i in range(0, len(unpacked), 2)]
    right = [unpacked[i + 1] for i in range(0, len(unpacked), 2)]
    return [left, right], rate


def read_wav(path, max_seconds=MAX_CHIME_SECONDS):
    """Read a 16-bit PCM WAV file as (mono_samples, sample_rate)."""
    ch_list, rate = _read_wav_raw(path, max_seconds=max_seconds)
    if len(ch_list) == 1:
        return ch_list[0], rate
    left, right = ch_list
    return [(left[i] + right[i]) // 2 for i in range(len(left))], rate


def read_wav_stereo(path, max_seconds=MAX_CHIME_SECONDS):
    """Read a 16-bit PCM WAV file as ((left, right), sample_rate)."""
    ch_list, rate = _read_wav_raw(path, max_seconds=max_seconds)
    if len(ch_list) == 1:
        return (ch_list[0], list(ch_list[0])), rate
    return (ch_list[0], ch_list[1]), rate


def resample_pcm(samples, src_rate, dst_rate):
    """Resample a mono 16-bit PCM sample list with anti-aliased sinc-windowed filtering."""
    if not samples or src_rate == dst_rate:
        return list(samples)
    src_n = len(samples)
    dst_n = max(1, int(round(src_n * dst_rate / src_rate)))
    if dst_n == 1:
        return [int(samples[0])]
    ratio = src_rate / dst_rate
    # Low-pass cutoff for downsampling; windowed-sinc kernel (half-width 4 taps)
    cutoff = min(1.0, dst_rate / src_rate) * 0.92
    radius = max(4, int(math.ceil(4.0 / cutoff))) if ratio > 1.0 else 4
    out = [0] * dst_n
    pi = math.pi
    for i in range(dst_n):
        center = i * ratio
        lo = max(0, int(math.floor(center)) - radius)
        hi = min(src_n - 1, int(math.ceil(center)) + radius)
        acc = 0.0
        wsum = 0.0
        for j in range(lo, hi + 1):
            dx = j - center
            if abs(dx) < 1e-9:
                w = cutoff
            else:
                x = pi * dx * cutoff
                # Hann window over [-radius, +radius]
                win = 0.5 * (1.0 + math.cos(pi * dx / (radius + 1.0)))
                w = (math.sin(x) / (pi * dx)) * win
            acc += samples[j] * w
            wsum += w
        v = int(round(acc / wsum)) if wsum > 1e-9 else 0
        if v > 32767:
            v = 32767
        elif v < -32768:
            v = -32768
        out[i] = v
    return out


def encode_dsp_adpcm_channel(samples, coefs=DEFAULT_DSP_COEFS):
    """Encode mono 16-bit PCM samples into Nintendo 3DS DSP-ADPCM 8-byte frames.

    Returns (frame_bytes, flat_16_coefficients). Each 8-byte frame encodes up
    to 14 samples (1-byte predictor/scale header + 7 bytes of high-nibble-first
    signed 4-bit residuals).
    """
    n = len(samples)
    if n == 0:
        return bytes(8), [v for pair in coefs for v in pair]
    out = bytearray()
    yn1 = 0
    yn2 = 0
    c1s = [c[0] for c in coefs]
    c2s = [c[1] for c in coefs]

    for start in range(0, n, 14):
        chunk = samples[start:start + 14]
        klen = len(chunk)
        best_err = 1 << 62
        best_header = 0
        best_nibbles = [0] * 14
        best_yn1 = yn1
        best_yn2 = yn2

        for pidx in range(8):
            c1 = c1s[pidx]
            c2 = c2s[pidx]
            max_res = 0
            p1, p2 = yn1, yn2
            for s in chunk:
                pred = (c1 * p1 + c2 * p2 + 1024) >> 11
                r = abs(s - pred)
                if r > max_res:
                    max_res = r
                p2, p1 = p1, s
            sc0 = 0
            while sc0 < 12 and (7 << sc0) < max_res:
                sc0 += 1

            for scale in (sc0, sc0 - 1, sc0 + 1):
                if scale < 0 or scale > 12:
                    continue
                step = 1 << scale
                half = step >> 1
                ty1, ty2 = yn1, yn2
                err = 0
                nibs = [0] * 14
                for j in range(klen):
                    s = chunk[j]
                    pred_raw = c1 * ty1 + c2 * ty2 + 1024
                    diff = s - (pred_raw >> 11)
                    if diff >= 0:
                        nib = (diff + half) >> scale
                        if nib > 7:
                            nib = 7
                    else:
                        nib = -((-diff + half) >> scale)
                        if nib < -8:
                            nib = -8
                    rec = (pred_raw + ((nib << scale) << 11)) >> 11
                    if rec > 32767:
                        rec = 32767
                    elif rec < -32768:
                        rec = -32768
                    d = s - rec
                    err += d * d
                    if err >= best_err:
                        break
                    nibs[j] = nib & 0xF
                    ty2, ty1 = ty1, rec
                else:
                    if err < best_err:
                        best_err = err
                        best_header = (pidx << 4) | scale
                        best_nibbles = nibs
                        best_yn1 = ty1
                        best_yn2 = ty2

        out.append(best_header)
        for j in range(0, 14, 2):
            out.append((best_nibbles[j] << 4) | best_nibbles[j + 1])
        yn1, yn2 = best_yn1, best_yn2

    return bytes(out), [v for pair in coefs for v in pair]


def decode_dsp_adpcm_channel(data, n_samples, flat_coefs):
    """Decode Nintendo 3DS DSP-ADPCM 8-byte frames back to 16-bit PCM samples."""
    out = []
    yn1 = 0
    yn2 = 0
    pos = 0
    while len(out) < n_samples and pos + 8 <= len(data):
        hdr = data[pos]
        pidx = (hdr >> 4) & 7
        scale = hdr & 0xF
        c1 = flat_coefs[pidx * 2]
        c2 = flat_coefs[pidx * 2 + 1]
        for b in data[pos + 1:pos + 8]:
            for sh in (4, 0):
                if len(out) >= n_samples:
                    break
                nib = (b >> sh) & 0xF
                if nib >= 8:
                    nib -= 16
                rec = (((nib << scale) << 11) + 1024 + c1 * yn1 + c2 * yn2) >> 11
                if rec > 32767:
                    rec = 32767
                elif rec < -32768:
                    rec = -32768
                out.append(rec)
                yn2, yn1 = yn1, rec
        pos += 8
    return out


def lz11(data):
    """LZ11 compression (the 3DS's 0x11 format): a greedy match finder over
    a 4 KB window, with a hash chain on 3-byte prefixes."""
    n = len(data)
    if n >= 1 << 24:
        out = bytearray(b"\x11\0\0\0" + struct.pack("<I", n))
    else:
        out = bytearray(struct.pack("<I", 0x11 | (n << 8)))
    heads, prev = {}, [-1] * n
    i = 0

    def insert(p):
        if p + 3 <= n:
            key = data[p:p + 3]
            prev[p] = heads.get(key, -1)
            heads[key] = p

    while i < n:
        flag_at = len(out)
        out.append(0)
        flags = 0
        for bit in range(8):
            if i >= n:
                break
            best_len, best_dist = 0, 0
            if i + 3 <= n:
                cand = heads.get(data[i:i + 3], -1)
                tries = 0
                while cand >= 0 and i - cand <= 0x1000 and tries < 64:
                    length = 3
                    limit = min(n - i, 0x10110)
                    while length < limit and data[cand + length] == data[i + length]:
                        length += 1
                    if length > best_len:
                        best_len, best_dist = length, i - cand
                        if length == limit:
                            break
                    cand = prev[cand]
                    tries += 1
            if best_len >= 3:
                flags |= 0x80 >> bit
                d = best_dist - 1
                if best_len <= 0x10:
                    out += bytes((((best_len - 1) << 4) | (d >> 8), d & 0xFF))
                elif best_len <= 0x110:
                    l = best_len - 0x11
                    out += bytes((l >> 4, ((l & 0xF) << 4) | (d >> 8), d & 0xFF))
                else:
                    l = best_len - 0x111
                    out += bytes((0x10 | (l >> 12), (l >> 4) & 0xFF, ((l & 0xF) << 4) | (d >> 8), d & 0xFF))
                for p in range(i, i + best_len):
                    insert(p)
                i += best_len
            else:
                out.append(data[i])
                insert(i)
                i += 1
        out[flag_at] = flags
    while len(out) % 4:
        out.append(0)
    return bytes(out)


def bcwav(samples, rate):
    """A mono 16-bit PCM BCWAV of samples, laid out as bannertool's."""
    pcm = struct.pack("<%dh" % len(samples), *samples)
    pad = (-len(pcm)) & 0x1F
    data_block = b"DATA" + struct.pack("<I", 0x20 + len(pcm) + pad) + bytes(0x18) + pcm + bytes(pad)
    info = bytearray(b"INFO" + struct.pack("<I", 0x40))
    info += struct.pack("<BBH", 1, 0, 0)                       # PCM16, no loop
    info += struct.pack("<IIII", rate, 0, len(samples), 0)    # rate, loop start, loop end, reserved
    info += struct.pack("<I", 1)                               # one channel
    info += struct.pack("<HHi", 0x7100, 0, 0x0C)               # its info, 0x0C after the table
    info += struct.pack("<HHi", 0x1F00, 0, 0x18)               # its samples: 0x18 into DATA's data
    info += struct.pack("<HHi", 0, 0, -1)                      # no ADPCM info
    info += struct.pack("<I", 0)
    info += bytes(0x40 - len(info))
    size = 0x40 + len(info) + len(data_block)
    head = bytearray(b"CWAV" + struct.pack("<HHII", 0xFEFF, 0x40, 0x02010000, size))
    head += struct.pack("<HH", 2, 0)
    head += struct.pack("<HHII", 0x7000, 0, 0x40, len(info))
    head += struct.pack("<HHII", 0x7001, 0, 0x40 + len(info), len(data_block))
    head += bytes(0x40 - len(head))
    return bytes(head + info + data_block)


def bcwav_dsp_adpcm(channels, rate):
    """Build a 3DS-native DSP-ADPCM BCWAV (encoding=2, 32-byte aligned).

    `channels` is a list of 1 or 2 equal-length 16-bit PCM sample lists
    (stereo 2-channel is recommended for 3DS HOME Menu CBMD banners).
    """
    if not channels or len(channels) > 2:
        raise ValueError(f"BCWAV supports 1 or 2 channels (got {len(channels)})")
    n_samples = len(channels[0])
    if n_samples <= 0 or any(len(ch) != n_samples for ch in channels):
        raise ValueError("BCWAV channels must be non-empty and equal length")

    encoded = []
    padded_chunks = []
    for ch in channels:
        raw, flat_coefs = encode_dsp_adpcm_channel(ch)
        pad = (-len(raw)) & 0x1F
        encoded.append((raw, flat_coefs))
        padded_chunks.append(raw + bytes(pad))

    n_ch = len(channels)
    ref_table_off = 0x1C
    ch_info_base = ref_table_off + 4 + n_ch * 8
    adpcm_base = ch_info_base + n_ch * 0x14

    info = bytearray(b"INFO" + struct.pack("<I", 0))
    info += struct.pack("<BBH", 2, 0, 0)                       # DSP-ADPCM, no loop
    info += struct.pack("<IIII", int(rate), 0, n_samples, 0)   # rate, loop_start, loop_end, reserved
    info += struct.pack("<I", n_ch)
    for c in range(n_ch):
        ch_off = ch_info_base + c * 0x14
        info += struct.pack("<HHi", 0x7100, 0, ch_off - ref_table_off)

    data_rel = 0x18
    for c in range(n_ch):
        ch_off = ch_info_base + c * 0x14
        adpcm_off = adpcm_base + c * 0x30
        info += struct.pack("<HHi", 0x1F00, 0, data_rel)       # relative to DATA + 8
        info += struct.pack("<HHi", 0x0300, 0, adpcm_off - ch_off)  # relative to ChannelInfo[c]
        info += struct.pack("<I", 0)
        data_rel += len(padded_chunks[c])

    for raw, flat_coefs in encoded:
        # 16*int16 coefs (32B) + init context (6B) + loop context (6B) + pad (4B -> 0x30)
        info += struct.pack(
            "<16hBBhhBBhhHH",
            *flat_coefs,
            raw[0], 0, 0, 0,
            0, 0, 0, 0,
            0, 0,
        )

    while len(info) % 0x20:
        info.append(0)
    struct.pack_into("<I", info, 4, len(info))

    payload = b"".join(padded_chunks)
    data_block = b"DATA" + struct.pack("<I", 0x20 + len(payload)) + bytes(0x18) + payload
    size = 0x40 + len(info) + len(data_block)
    head = bytearray(b"CWAV" + struct.pack("<HHII", 0xFEFF, 0x40, 0x02010000, size))
    head += struct.pack("<HH", 2, 0)
    head += struct.pack("<HHII", 0x7000, 0, 0x40, len(info))
    head += struct.pack("<HHII", 0x7001, 0, 0x40 + len(info), len(data_block))
    head += bytes(0x40 - len(head))
    return bytes(head + info + data_block)


def _normalize_banner_audio(samples, rate):
    """Return stereo (left, right) channels suitable for a 3DS HOME Menu BCWAV."""
    if samples is None:
        silent = [0] * max(14, int(rate))
        return [silent, list(silent)]
    if (
        isinstance(samples, (tuple, list))
        and len(samples) == 2
        and isinstance(samples[0], (list, tuple))
        and isinstance(samples[1], (list, tuple))
    ):
        return [list(samples[0]), list(samples[1])]
    mono = list(samples)
    return [mono, list(mono)]


def banner(cgfx, samples=None, rate=BANNER_AUDIO_RATE, encoding="dsp_adpcm"):
    """The .bnr's bytes: the CBMD with the CGFX (for every region) and the sound."""
    channels = _normalize_banner_audio(samples, rate)
    if encoding == "pcm16":
        cwav_bytes = bcwav(channels[0], rate)
    elif encoding == "dsp_adpcm":
        cwav_bytes = bcwav_dsp_adpcm(channels, rate)
    else:
        raise ValueError(f"unsupported BCWAV encoding: {encoding!r}")
    packed = lz11(cgfx)
    cwav_at = 0x88 + len(packed)
    cwav_at = (cwav_at + 0x1F) & ~0x1F
    head = bytearray(b"CBMD" + bytes(4))
    head += struct.pack("<14I", 0x88, *([0] * 13))
    head += bytes(0x84 - len(head))
    head += struct.pack("<I", cwav_at)
    out = head + packed
    out += bytes(cwav_at - len(out))
    return bytes(out + cwav_bytes)


def unlz11(data):
    """LZ11 decompression (to check lz11)."""
    size = data[1] | data[2] << 8 | data[3] << 16
    pos = 4
    if size == 0:
        size = struct.unpack_from("<I", data, 4)[0]
        pos = 8
    out = bytearray()
    while len(out) < size:
        flags = data[pos]
        pos += 1
        for bit in range(8):
            if len(out) >= size:
                break
            if not flags & (0x80 >> bit):
                out.append(data[pos])
                pos += 1
                continue
            b = data[pos]
            ind = b >> 4
            if ind == 0:
                length = ((b & 0xF) << 4 | data[pos + 1] >> 4) + 0x11
                disp = ((data[pos + 1] & 0xF) << 8 | data[pos + 2]) + 1
                pos += 3
            elif ind == 1:
                length = ((b & 0xF) << 12 | data[pos + 1] << 4 | data[pos + 2] >> 4) + 0x111
                disp = ((data[pos + 2] & 0xF) << 8 | data[pos + 3]) + 1
                pos += 4
            else:
                length = ind + 1
                disp = ((b & 0xF) << 8 | data[pos + 1]) + 1
                pos += 2
            for _ in range(length):
                out.append(out[-disp])
    return bytes(out)
