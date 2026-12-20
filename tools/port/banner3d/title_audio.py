"""Extract the 3DS HOME Menu banner chime from the game's title screen music.

Reads STRM #0 (`STRM_TITLE`) from `swan_sound_data.sdat` inside the player's
own ROM, `.pak`, or extracted NitroFS folder using seek/read (so the 89-135 MB
SDAT is never loaded into RAM), slices the iconic 2.95-second Pokemon Main
Theme orchestral fanfare (15.60s..18.55s on standard BW2 `STRM_TITLE`, or the
first non-silent onset for shorter custom hack title streams), downmixes to
mono 16-bit PCM with smooth cosine fade-in/fade-out and gentle normalization,
and returns `(samples, sample_rate)` ready for `bnr.bcwav()`.

Supports Nitro STRM codecs 0 (PCM8), 1 (PCM16), and 2 (IMA-ADPCM), both
single-block (`n_blocks == 1`) and multi-block (`n_blocks > 1`).

Pure Python standard library only. Zero copyrighted audio is stored in git.
"""
from __future__ import annotations

import io
import math
import struct
from pathlib import Path

import bnr
import rom

TITLE_SDAT_PATH = "swan_sound_data.sdat"
TITLE_STREAM_ID = 0
CHIME_DURATION_SECONDS = 2.85
BANNER_SAMPLE_RATE = 22050
# On the standard 112-second BW2 STRM_TITLE, 15.60s..18.45s is the soaring
# Pokemon Main Theme brass fanfare pickup and opening phrase.
BW2_FANFARE_START_SECONDS = 15.60
FADE_IN_SECONDS = 0.015
FADE_OUT_SECONDS = 0.38
TARGET_PEAK = 0.85
MAX_GAIN = 1.35

_IMA_INDEX_TABLE = (-1, -1, -1, -1, 2, 4, 6, 8)
_IMA_STEP_TABLE = (
    7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31,
    34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143,
    157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658,
    724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024,
    3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899,
    15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767,
)


def _read_exact(stream, offset: int, size: int) -> bytes:
    stream.seek(offset)
    data = stream.read(size)
    if len(data) != size:
        raise ValueError(f"truncated SDAT/STRM read at {offset:#x} ({len(data)} < {size})")
    return data


def _decode_ima_block(block: bytes, num_samples: int) -> list[int]:
    """Decode one Nitro STRM IMA-ADPCM channel block (4-byte header + nibbles)."""
    if len(block) < 4:
        return []
    pred, step_idx = struct.unpack_from("<hH", block, 0)
    step_idx = max(0, min(88, step_idx & 0x7F))
    out = []
    pos = 4
    n = len(block)
    while len(out) < num_samples and pos < n:
        byte = block[pos]
        pos += 1
        for shift in (0, 4):
            if len(out) >= num_samples:
                break
            nib = (byte >> shift) & 0xF
            step = _IMA_STEP_TABLE[step_idx]
            diff = step >> 3
            if nib & 1:
                diff += step >> 2
            if nib & 2:
                diff += step >> 1
            if nib & 4:
                diff += step
            if nib & 8:
                pred -= diff
            else:
                pred += diff
            if pred > 32767:
                pred = 32767
            elif pred < -32768:
                pred = -32768
            step_idx += _IMA_INDEX_TABLE[nib & 7]
            if step_idx < 0:
                step_idx = 0
            elif step_idx > 88:
                step_idx = 88
            out.append(pred)
    return out


def _decode_strm_slice_channels(
    stream,
    strm_base: int,
    *,
    codec: int,
    channels: int,
    n_samples: int,
    data_off: int,
    n_blocks: int,
    block_len: int,
    block_samples: int,
    last_block_len: int,
    last_block_samples: int,
    start_sample: int,
    count: int,
) -> list[list[float]]:
    """Decode [start_sample, start_sample + count) from a Nitro STRM as per-channel float PCM."""
    if channels < 1 or channels > 2:
        raise ValueError(f"unsupported STRM channel count: {channels}")
    start_sample = max(0, min(start_sample, n_samples))
    end_sample = max(start_sample, min(start_sample + count, n_samples))
    want = end_sample - start_sample
    if want <= 0:
        return [[] for _ in range(channels)]

    data_base = strm_base + data_off

    # Fast seek-only path for uncompressed PCM16 / PCM8 in single-block streams (standard BW2 STRM_TITLE)
    if n_blocks == 1 and codec in (0, 1):
        ch_stride = last_block_len if last_block_len else block_len
        bps = 2 if codec == 1 else 1
        fmt = f"<{want}h" if codec == 1 else f"<{want}b"
        scale = 1.0 if codec == 1 else 256.0
        ch0_raw = _read_exact(stream, data_base + start_sample * bps, want * bps)
        ch0 = [s * scale for s in struct.unpack(fmt, ch0_raw)]
        if channels == 1:
            return [ch0]
        ch1_raw = _read_exact(stream, data_base + ch_stride + start_sample * bps, want * bps)
        ch1 = [s * scale for s in struct.unpack(fmt, ch1_raw)]
        return [ch0, ch1]

    # Multi-block or IMA-ADPCM path: decode only blocks overlapping [start_sample, end_sample)
    if block_samples <= 0:
        raise ValueError("invalid STRM block_samples")
    first_blk = start_sample // block_samples
    last_blk = min(n_blocks - 1, (end_sample - 1) // block_samples)
    out: list[list[float]] = [[] for _ in range(channels)]

    for blk in range(first_blk, last_blk + 1):
        is_last = blk == n_blocks - 1
        b_len = last_block_len if is_last else block_len
        b_samp = last_block_samples if is_last else block_samples
        blk_off = data_base + blk * block_len * channels
        ch_data = []
        for ch in range(channels):
            raw = _read_exact(stream, blk_off + ch * b_len, b_len)
            if codec == 1:
                ns = min(b_samp, len(raw) // 2)
                ch_data.append(struct.unpack_from(f"<{ns}h", raw, 0))
            elif codec == 0:
                ns = min(b_samp, len(raw))
                ch_data.append([s * 256 for s in struct.unpack_from(f"<{ns}b", raw, 0)])
            elif codec == 2:
                ch_data.append(_decode_ima_block(raw, b_samp))
            else:
                raise ValueError(f"unsupported STRM codec: {codec}")

        blk_start_samp = blk * block_samples
        lo = max(0, start_sample - blk_start_samp)
        hi = min(len(ch_data[0]), end_sample - blk_start_samp)
        if channels == 2:
            hi = min(hi, len(ch_data[1]))
        for ch in range(channels):
            out[ch].extend(float(ch_data[ch][i]) for i in range(lo, hi))
    return out


def _decode_strm_slice_mono(stream, strm_base: int, **kwargs) -> list[float]:
    """Decode [start_sample, start_sample + count) from a Nitro STRM to mono float PCM."""
    ch_lists = _decode_strm_slice_channels(stream, strm_base, **kwargs)
    if len(ch_lists) == 1:
        return ch_lists[0]
    left, right = ch_lists
    return [(left[i] + right[i]) * 0.5 for i in range(min(len(left), len(right)))]


def _shape_chime_channels(raw_channels: list[list[float]], rate: int) -> list[list[int]]:
    """Apply linked peak normalization and smooth cosine fade-in/fade-out across channels."""
    if not raw_channels or not raw_channels[0]:
        return [[0] * rate for _ in range(max(1, len(raw_channels)))]
    n = min(len(ch) for ch in raw_channels)
    peak = max((abs(x) for ch in raw_channels for x in ch[:n]), default=0.0)
    if peak < 1.0:
        return [[0] * n for _ in raw_channels]
    gain = min(MAX_GAIN, (32767.0 * TARGET_PEAK) / peak)
    fi = min(n // 4, int(round(FADE_IN_SECONDS * rate)))
    fo = min(n // 2, int(round(FADE_OUT_SECONDS * rate)))
    env = [gain] * n
    for i in range(fi):
        env[i] *= 0.5 * (1.0 - math.cos(math.pi * i / fi))
    for i in range(n - fo, n):
        u = (n - 1 - i) / fo
        env[i] *= 0.5 * (1.0 - math.cos(math.pi * u))
    shaped: list[list[int]] = []
    for ch in raw_channels:
        out = [0] * n
        for i in range(n):
            v = int(round(ch[i] * env[i]))
            if v > 32767:
                v = 32767
            elif v < -32768:
                v = -32768
            out[i] = v
        shaped.append(out)
    return shaped


def _shape_chime(raw: list[float], rate: int) -> list[int]:
    """Apply gentle peak normalization and smooth cosine fade-in/fade-out."""
    return _shape_chime_channels([raw], rate)[0]


def _extract_title_channels_from_sdat_stream(
    stream,
    sdat_base: int = 0,
    sdat_size: int | None = None,
    *,
    stream_id: int = TITLE_STREAM_ID,
    start_seconds: float | None = None,
    duration_seconds: float = CHIME_DURATION_SECONDS,
) -> tuple[list[list[float]], int]:
    """Parse SDAT/STRM and return raw float channel lists and native sample rate."""
    hdr = _read_exact(stream, sdat_base, 64)
    if hdr[:4] != b"SDAT":
        raise ValueError(f"expected SDAT archive, got {hdr[:4]!r}")
    _symb_off, _symb_sz, info_off, _info_sz, fat_off, _fat_sz = struct.unpack_from("<6I", hdr, 16)
    if info_off == 0 or fat_off == 0:
        raise ValueError("SDAT missing INFO or FAT block")

    # INFO block record list 7 is STRM
    strm_info_rel = struct.unpack("<I", _read_exact(stream, sdat_base + info_off + 8 + 7 * 4, 4))[0]
    strm_list_off = sdat_base + info_off + strm_info_rel
    strm_count = struct.unpack("<I", _read_exact(stream, strm_list_off, 4))[0]
    if stream_id >= strm_count:
        raise ValueError(f"SDAT has {strm_count} streams, not {stream_id + 1}")
    rec_rel = struct.unpack("<I", _read_exact(stream, strm_list_off + 4 + stream_id * 4, 4))[0]
    if rec_rel == 0:
        raise ValueError(f"SDAT stream {stream_id} is null")

    file_id = struct.unpack("<H", _read_exact(stream, sdat_base + info_off + rec_rel, 2))[0]
    fat_count = struct.unpack("<I", _read_exact(stream, sdat_base + fat_off + 8, 4))[0]
    if file_id >= fat_count:
        raise ValueError(f"SDAT FAT has {fat_count} files, not {file_id + 1}")
    f_off, f_sz = struct.unpack("<II", _read_exact(stream, sdat_base + fat_off + 12 + file_id * 16, 8))
    if sdat_size is not None and f_off + f_sz > sdat_size:
        raise ValueError("STRM file extends past SDAT bounds")

    strm_base = sdat_base + f_off
    strm_hdr = _read_exact(stream, strm_base, 0x60)
    if strm_hdr[:4] != b"STRM":
        raise ValueError(f"expected STRM block, got {strm_hdr[:4]!r}")
    (
        codec,
        _loop,
        channels,
        _pad,
        rate,
        _time,
        _loop_start,
        n_samples,
        data_off,
        n_blocks,
        block_len,
        block_samples,
        last_block_len,
        last_block_samples,
    ) = struct.unpack_from("<BBBBHHIIIIIIII", strm_hdr, 24)
    if rate <= 0 or n_samples <= 0:
        raise ValueError("STRM has invalid sample rate or length")

    dur = min(duration_seconds, 3.0)
    want_samples = min(n_samples, int(round(dur * rate)))
    total_seconds = n_samples / rate

    if start_seconds is not None:
        chosen_start = max(0.0, min(start_seconds, max(0.0, total_seconds - dur)))
    elif total_seconds >= BW2_FANFARE_START_SECONDS + dur:
        chosen_start = BW2_FANFARE_START_SECONDS
    else:
        # Custom shorter title stream: scan the first few seconds for the first audible onset
        probe_n = min(n_samples, int(round(min(total_seconds, 6.0) * rate)))
        probe = _decode_strm_slice_mono(
            stream,
            strm_base,
            codec=codec,
            channels=channels,
            n_samples=n_samples,
            data_off=data_off,
            n_blocks=n_blocks,
            block_len=block_len,
            block_samples=block_samples,
            last_block_len=last_block_len,
            last_block_samples=last_block_samples,
            start_sample=0,
            count=probe_n,
        )
        onset_samp = 0
        win = max(1, rate // 50)
        for i in range(0, max(1, len(probe) - win), win):
            pk = max(abs(x) for x in probe[i:i + win])
            if pk >= 32768.0 * 0.025:
                onset_samp = max(0, i - win)
                break
        chosen_start = min(onset_samp / rate, max(0.0, total_seconds - dur))

    raw_ch = _decode_strm_slice_channels(
        stream,
        strm_base,
        codec=codec,
        channels=channels,
        n_samples=n_samples,
        data_off=data_off,
        n_blocks=n_blocks,
        block_len=block_len,
        block_samples=block_samples,
        last_block_len=last_block_len,
        last_block_samples=last_block_samples,
        start_sample=int(round(chosen_start * rate)),
        count=want_samples,
    )
    return raw_ch, rate


def extract_title_chime_from_sdat_stream(
    stream,
    sdat_base: int = 0,
    sdat_size: int | None = None,
    *,
    stream_id: int = TITLE_STREAM_ID,
    start_seconds: float | None = None,
    duration_seconds: float = CHIME_DURATION_SECONDS,
) -> tuple[list[int], int]:
    """Extract `(mono_pcm16_samples, sample_rate)` for STRM `stream_id` from an SDAT stream."""
    raw_ch, rate = _extract_title_channels_from_sdat_stream(
        stream,
        sdat_base,
        sdat_size,
        stream_id=stream_id,
        start_seconds=start_seconds,
        duration_seconds=duration_seconds,
    )
    if len(raw_ch) == 1:
        mono = raw_ch[0]
    else:
        mono = [(raw_ch[0][i] + raw_ch[1][i]) * 0.5 for i in range(min(len(raw_ch[0]), len(raw_ch[1])))]
    return _shape_chime(mono, rate), rate


def extract_title_chime_stereo_from_sdat_stream(
    stream,
    sdat_base: int = 0,
    sdat_size: int | None = None,
    *,
    stream_id: int = TITLE_STREAM_ID,
    start_seconds: float | None = None,
    duration_seconds: float = CHIME_DURATION_SECONDS,
    target_rate: int = BANNER_SAMPLE_RATE,
) -> tuple[tuple[list[int], list[int]], int]:
    """Extract `((left, right), sample_rate)` resampled for a 3DS HOME Menu DSP-ADPCM BCWAV."""
    raw_ch, rate = _extract_title_channels_from_sdat_stream(
        stream,
        sdat_base,
        sdat_size,
        stream_id=stream_id,
        start_seconds=start_seconds,
        duration_seconds=duration_seconds,
    )
    shaped = _shape_chime_channels(raw_ch, rate)
    if len(shaped) == 1:
        shaped = [shaped[0], list(shaped[0])]
    out_rate = rate
    if target_rate and rate > target_rate:
        shaped = [bnr.resample_pcm(ch, rate, target_rate) for ch in shaped]
        out_rate = target_rate
        # Keep exact zero endpoints after windowed-sinc resampling
        for ch in shaped:
            if ch:
                ch[0] = 0
                ch[-1] = 0
    return (shaped[0], shaped[1]), out_rate


def extract_title_chime_from_sdat_bytes(
    sdat_bytes: bytes,
    *,
    stream_id: int = TITLE_STREAM_ID,
    start_seconds: float | None = None,
    duration_seconds: float = CHIME_DURATION_SECONDS,
) -> tuple[list[int], int]:
    """Extract `(mono_pcm16_samples, sample_rate)` from in-memory SDAT bytes."""
    return extract_title_chime_from_sdat_stream(
        io.BytesIO(sdat_bytes),
        0,
        len(sdat_bytes),
        stream_id=stream_id,
        start_seconds=start_seconds,
        duration_seconds=duration_seconds,
    )


def extract_title_chime_stereo_from_sdat_bytes(
    sdat_bytes: bytes,
    *,
    stream_id: int = TITLE_STREAM_ID,
    start_seconds: float | None = None,
    duration_seconds: float = CHIME_DURATION_SECONDS,
    target_rate: int = BANNER_SAMPLE_RATE,
) -> tuple[tuple[list[int], list[int]], int]:
    """Extract `((left, right), sample_rate)` from in-memory SDAT bytes."""
    return extract_title_chime_stereo_from_sdat_stream(
        io.BytesIO(sdat_bytes),
        0,
        len(sdat_bytes),
        stream_id=stream_id,
        start_seconds=start_seconds,
        duration_seconds=duration_seconds,
        target_rate=target_rate,
    )


def extract_title_chime_from_rom_file(
    rom_path: str | Path,
    *,
    sdat_path: str = TITLE_SDAT_PATH,
) -> tuple[list[int], int]:
    """Extract the title music chime directly from an `.nds` file via seek/read."""
    with Path(rom_path).open("rb") as stream:
        offset, size = rom.file_span(stream, sdat_path)
        return extract_title_chime_from_sdat_stream(stream, offset, size)


def extract_title_chime_stereo_from_rom_file(
    rom_path: str | Path,
    *,
    sdat_path: str = TITLE_SDAT_PATH,
    target_rate: int = BANNER_SAMPLE_RATE,
) -> tuple[tuple[list[int], list[int]], int]:
    """Extract the stereo title music chime directly from an `.nds` file via seek/read."""
    with Path(rom_path).open("rb") as stream:
        offset, size = rom.file_span(stream, sdat_path)
        return extract_title_chime_stereo_from_sdat_stream(stream, offset, size, target_rate=target_rate)


def extract_title_chime_from_pak(
    pak_path: str | Path,
    manifest_path: str | Path,
    *,
    sdat_path: str = TITLE_SDAT_PATH,
) -> tuple[list[int], int]:
    """Extract the title music chime directly from a BW2PAK `.pak` file via seek/read."""
    _game, offset, size = rom.file_span_from_pak(pak_path, manifest_path, sdat_path)
    with Path(pak_path).open("rb") as stream:
        return extract_title_chime_from_sdat_stream(stream, offset, size)


def extract_title_chime_stereo_from_pak(
    pak_path: str | Path,
    manifest_path: str | Path,
    *,
    sdat_path: str = TITLE_SDAT_PATH,
    target_rate: int = BANNER_SAMPLE_RATE,
) -> tuple[tuple[list[int], list[int]], int]:
    """Extract the stereo title music chime directly from a BW2PAK `.pak` file via seek/read."""
    _game, offset, size = rom.file_span_from_pak(pak_path, manifest_path, sdat_path)
    with Path(pak_path).open("rb") as stream:
        return extract_title_chime_stereo_from_sdat_stream(stream, offset, size, target_rate=target_rate)


def extract_title_chime_from_data_pack(
    data_pack_dir: str | Path,
    *,
    sdat_path: str = TITLE_SDAT_PATH,
) -> tuple[list[int], int]:
    """Extract the title music chime from an extracted NitroFS folder."""
    target = Path(data_pack_dir) / Path(*sdat_path.split("/"))
    if not target.is_file():
        raise ValueError(f"missing {sdat_path} under {data_pack_dir}")
    with target.open("rb") as stream:
        return extract_title_chime_from_sdat_stream(stream, 0, target.stat().st_size)


def extract_title_chime_stereo_from_data_pack(
    data_pack_dir: str | Path,
    *,
    sdat_path: str = TITLE_SDAT_PATH,
    target_rate: int = BANNER_SAMPLE_RATE,
) -> tuple[tuple[list[int], list[int]], int]:
    """Extract the stereo title music chime from an extracted NitroFS folder."""
    target = Path(data_pack_dir) / Path(*sdat_path.split("/"))
    if not target.is_file():
        raise ValueError(f"missing {sdat_path} under {data_pack_dir}")
    with target.open("rb") as stream:
        return extract_title_chime_stereo_from_sdat_stream(
            stream, 0, target.stat().st_size, target_rate=target_rate
        )
