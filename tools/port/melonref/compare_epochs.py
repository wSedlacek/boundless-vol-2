#!/usr/bin/env python3
"""Compare LCD pixels using observed input clocks, without searching images for offsets.

The raw fixed-offset gate remains useful and separate. This gate accounts for
measured CPU loading stalls and refuses to skip a distinct reference image.
Only canonical-speed captures with at most one input call per emulated V-blank qualify.
"""
import argparse
from bisect import bisect_right
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_resident_replay import validate_presentation_trace
from compare import port_frames, melon_frames, worst


def epoch_map(native, reference, first_vblank, count):
    """Map LCD epochs from independently observed calls, never from pixel similarity."""
    ticks = sorted(set(native) & set(reference))
    if len(ticks) < 2 or any(b != a + 1 for a, b in zip(ticks, ticks[1:])):
        raise ValueError('need consecutive common input observations')
    for tick in ticks:
        for key in ('display', 'bright'):
            if native[tick][key] != reference[tick][key]:
                raise ValueError(f'input {tick} differs in {key}; clocks cannot establish equivalent state')
    nv = [native[t]['frame'] for t in ticks]
    rv = [reference[t]['frame'] for t in ticks]
    for i in range(len(ticks) - 1):
        nd, rd = nv[i + 1] - nv[i], rv[i + 1] - rv[i]
        if nd < 1 or rd < 1:
            raise ValueError('input clocks must advance; accelerated/ambiguous captures are unsupported')
        if nd != rd and min(nd, rd) != 1:
            raise ValueError('unequal multi-frame stalls need finer observations; refusing inferred alignment')
    if first_vblank < nv[0] or first_vblank + count - 1 > nv[-1]:
        raise ValueError('input observations do not cover the complete requested capture window')
    result, anchors = [], []
    last_offset = None
    for frame in range(count):
        absolute = first_vblank + frame
        i = bisect_right(nv, absolute) - 1
        elapsed = absolute - nv[i]
        if i + 1 < len(ticks):
            # While the native CPU stalls, never advance past the next observed
            # reference call. A faster native CPU may omit only repeated images;
            # distinct reference images are checked explicitly below.
            elapsed = min(elapsed, rv[i + 1] - rv[i] - 1)
        target = rv[i] + elapsed
        offset = target - absolute
        if offset != last_offset:
            anchors.append({'native_frame': frame, 'input_tick': ticks[i],
                            'native_vblank': absolute, 'reference_frame': target})
            last_offset = offset
        result.append(target)
    return result, anchors, len(ticks)


def read_clocks(trace_path, reference_log, screen):
    info = validate_presentation_trace(trace_path)
    with Path(trace_path).open() as stream:
        next(stream)
        rows = list(csv.DictReader(stream, delimiter='\t'))
    native = {}
    for row in rows:
        if row['kind'] != '5' or row['screen'] != str(screen):
            continue
        tick = int(row['stamp'])
        if tick in native:
            raise ValueError('duplicate native input observation')
        native[tick] = {'frame': int(row['vblank']), 'display': int(row['target']), 'bright': int(row['bright'])}
    text = Path(reference_log).read_text()
    if '[input] observing actual GFL_HIDUpdate calls' not in text or 'legacy byte-counter' in text:
        raise ValueError('reference must use the actual input-call observer')
    capture = re.search(r'\[capture\] first DS frame (\d+) after game input frame (\d+)', text)
    if not capture:
        raise ValueError('reference capture origin is missing')
    tag = 'upper-registers' if screen == 0 else 'registers'
    reference = {}
    for tick, frame, display, bright in re.findall(
            r'\[' + tag + r'\] game=(\d+) DS=(\d+)(?: line=\d+)? display=([0-9a-f]+) bright=([0-9a-f]+)', text):
        tick = int(tick)
        if tick in reference:
            raise ValueError('duplicate reference input observation')
        reference[tick] = {'frame': int(frame), 'display': int(display, 16), 'bright': int(bright, 16)}
    return native, reference, info['first_vblank'], int(capture[1])


def compare_mapped(port, reference, mapped, reference_first, screen, tolerance):
    indices = [frame - reference_first for frame in mapped]
    if not indices or min(indices) < 0 or max(indices) >= len(reference):
        raise ValueError('observed mapping extends beyond reference pixels')
    if any(b < a for a, b in zip(indices, indices[1:])):
        raise ValueError('observed mapping runs backwards')
    failures, skipped = [], []
    for frame, target in enumerate(indices):
        error = worst(port[frame][screen], reference[target][screen])
        if error > tolerance:
            failures.append({'native_frame': frame, 'reference_frame': mapped[frame], 'worst': error})
        if not frame:
            continue
        previous = indices[frame - 1]
        for omitted in range(previous + 1, target):
            # A CPU loading interval cannot license dropping an image that is
            # distinct from both surrounding images actually shown by the port.
            a = worst(reference[omitted][screen], port[frame - 1][screen])
            b = worst(reference[omitted][screen], port[frame][screen])
            if min(a, b) > tolerance:
                skipped.append({'reference_frame': omitted + reference_first,
                                'between_native_frames': [frame - 1, frame]})
    return failures, skipped


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--trace', type=Path, required=True)
    parser.add_argument('--reference-log', type=Path, required=True)
    parser.add_argument('--screen', choices=('upper', 'lower'), required=True)
    parser.add_argument('--count', type=int)
    parser.add_argument('--tolerance', type=int, default=1)
    parser.add_argument('--json', type=Path, required=True)
    args = parser.parse_args()
    if args.json.resolve() in {path.resolve() for path in (args.capture, args.reference, args.trace, args.reference_log)}:
        parser.error('JSON output must not overwrite a comparison input')
    screen = ('upper', 'lower').index(args.screen)
    port = port_frames(args.capture)
    count = len(port) if args.count is None else args.count
    if not 1 <= count <= len(port) or not 0 <= args.tolerance <= 31:
        parser.error('invalid capture count or tolerance')
    native, clocks, first, ref_first = read_clocks(args.trace, args.reference_log, screen)
    mapped, anchors, checked = epoch_map(native, clocks, first, count)
    reference, _ = melon_frames(args.reference)
    failures, skipped = compare_mapped(port, reference, mapped, ref_first, screen, args.tolerance)
    report = {'alignment': 'actual input-call clocks; no pixel offset search', 'screen': args.screen,
              'native_frames': count, 'input_states_checked': checked, 'tolerance': args.tolerance,
              'epoch_anchors': anchors, 'frames_over_tolerance': failures, 'distinct_reference_images_skipped': skipped,
              'result': 'pass' if not failures and not skipped else 'fail',
              'scope': 'selected pixel grid and observed input states; not cycle-equivalent CPU loading or whole-game acceptance'}
    report['inputs'] = {}
    for name, path in [('native_capture', args.capture), ('reference_capture', args.reference),
                       ('native_trace', args.trace), ('reference_log', args.reference_log)]:
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        report['inputs'][name] = {'path': str(path.resolve()), 'sha256': digest.hexdigest()}
    args.json.write_text(json.dumps(report, indent=2) + '\n')
    print(f'{args.screen}: {count} frames, {checked} input states; {len(failures)} pixel failures, '
          f'{len(skipped)} distinct images skipped; {report["result"]}')
    return 0 if report['result'] == 'pass' else 1


if __name__ == '__main__':
    sys.exit(main())
