#!/usr/bin/env python3
"""Stage D: the port's picture against the DS's, frame by frame (docs/3ds/PIPELINE_PORT.md).

The port's side is a debug build's capture (capture.raw: at each V-blank, each screen's DS picture at a 64 x 48
grid of points, RGB565; game/resident/port_compose_pica.c NitroPort_ComposeCapture). The DS's side is melonref's
frames (256 x 384 BGRA a frame, the upper screen then the lower), sampled at the same points (the middle of each
4 x 4 of the DS's pixels). Both are compared in the DS's 5 bits a channel.

The two runs drift apart by whole frames at loads (the DS reads its card slower), so the sequences are lined up by
the offset that matches them best. Reported: the offset, each frame's worst channel difference, and where each
screen's picture changes on either side (a frame the DS shows that the port doesn't, or the other way round, is a
change on one side only).

Use --offset for a known event alignment. This reads only the reference
frames in the requested window. Add --check to fail on differences.
Add --diagnose to classify pixel overs as cadence shifts (port early/late
vs a neighbor DS frame) or true content deltas, and to note skipped DS
intermediates the port never shows.

  compare.py <capture.raw> <melonref.raw> [--offset N] [--check] [--tolerance N]
             [--screens both|upper|lower] [--diagnose] [--json out.json]
"""
import argparse
import json
from pathlib import Path
import sys

W, H = 64, 48
POINTS = W * H
SCREEN_INDEX = {'upper': 0, 'lower': 1}
SCREEN_NAMES = ('upper', 'lower')


def port_frames(path):
    data = Path(path).read_bytes()
    size = 2 * POINTS * 2
    if not data or len(data) % size:
        raise ValueError(f'{path}: expected nonempty whole RGB565 capture frames ({size} bytes each)')
    frames = []
    for f in range(len(data) // size):
        chunk = data[f * size:(f + 1) * size]
        screens = []
        for s in range(2):
            px = []
            for i in range(POINTS):
                v = chunk[(s * POINTS + i) * 2] | chunk[(s * POINTS + i) * 2 + 1] << 8
                px.append(((v >> 11) & 31, (v >> 6) & 31, v & 31))
            screens.append(px)
        frames.append(screens)
    return frames


def melon_frames(path, first=0, count=None):
    size = 256 * 384 * 4
    frames = []
    with open(path, 'rb') as stream:
        length = stream.seek(0, 2)
        if not length or length % size:
            raise ValueError(f'{path}: expected nonempty whole BGRA reference frames ({size} bytes each)')
        total = length // size
        if first >= total or (count is not None and first + count > total):
            raise ValueError(f'{path}: requested comparison extends beyond its {total} frames')
        stream.seek(first * size)
        for _ in range(total - first if count is None else count):
            chunk = stream.read(size)
            if len(chunk) < size:
                raise ValueError(f'{path}: incomplete frame during read')
            screens = []
            for s in range(2):
                px = []
                for j in range(H):
                    y = s * 192 + j * 4 + 2
                    for i in range(W):
                        o = (y * 256 + i * 4 + 2) * 4
                        b, g, r = chunk[o], chunk[o + 1], chunk[o + 2]
                        px.append((r >> 3, g >> 3, b >> 3))
                screens.append(px)
            frames.append(screens)
    return frames, total


def worst(a, b):
    return max(max(abs(p[0] - q[0]), abs(p[1] - q[1]), abs(p[2] - q[2])) for p, q in zip(a, b))


def mean(a, b):
    return sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2]) for p, q in zip(a, b)) / (3 * len(a))


def changes(frames, s):
    return [f for f in range(1, len(frames)) if frames[f][s] != frames[f - 1][s]]


def changed_points(a, b):
    return sum(1 for p, q in zip(a, b) if p != q)


def diagnose_screen(port, aligned, screen, tolerance):
    """Classify overs and cadence residuals for one screen.

    Returns a dict with pixel diagnoses and cadence notes. A frame whose
    port picture matches DS[f-1] or DS[f+1] within tolerance is a one-frame
    cadence shift (late / early), not a lasting content delta. A DS-only
    change whose picture never appears on the port side is a skipped
    intermediate.
    """
    overs = []
    for f in range(len(port)):
        w = worst(port[f][screen], aligned[f][screen])
        if w <= tolerance:
            continue
        w_prev = worst(port[f][screen], aligned[f - 1][screen]) if f > 0 else None
        w_next = worst(port[f][screen], aligned[f + 1][screen]) if f + 1 < len(aligned) else None
        if w_prev is not None and w_prev <= tolerance:
            kind = 'port_late'
        elif w_next is not None and w_next <= tolerance:
            kind = 'port_early'
        else:
            kind = 'content'
        overs.append({
            'frame': f,
            'worst': w,
            'worst_vs_prev': w_prev,
            'worst_vs_next': w_next,
            'kind': kind,
            'port_changed': f > 0 and port[f][screen] != port[f - 1][screen],
            'ds_changed': f > 0 and aligned[f][screen] != aligned[f - 1][screen],
            'changed_points_port': changed_points(port[f - 1][screen], port[f][screen]) if f > 0 else 0,
            'changed_points_ds': changed_points(aligned[f - 1][screen], aligned[f][screen]) if f > 0 else 0,
        })

    pc, dc = changes(port, screen), changes(aligned, screen)
    port_only = sorted(set(pc) - set(dc))
    ds_only = sorted(set(dc) - set(pc))
    cadence = []
    for f in ds_only:
        matches_port = any(worst(aligned[f][screen], port[p][screen]) <= tolerance for p in range(len(port)))
        cadence.append({
            'frame': f,
            'side': 'ds_only',
            'skipped_intermediate': not matches_port,
            'changed_points': changed_points(aligned[f - 1][screen], aligned[f][screen]),
        })
    for f in port_only:
        matches_ds = any(worst(port[f][screen], aligned[d][screen]) <= tolerance for d in range(len(aligned)))
        kind = 'unknown'
        if f + 1 < len(aligned) and worst(port[f][screen], aligned[f + 1][screen]) <= tolerance:
            kind = 'port_early'
        elif f > 0 and worst(port[f][screen], aligned[f - 1][screen]) <= tolerance:
            kind = 'port_late_hold'
        cadence.append({
            'frame': f,
            'side': 'port_only',
            'kind': kind,
            'matches_any_ds': matches_ds,
            'changed_points': changed_points(port[f - 1][screen], port[f][screen]),
        })
    return {
        'frames_over': overs,
        'port_only': port_only,
        'ds_only': ds_only,
        'cadence': cadence,
    }


def format_diagnosis(name, diagnosis, tolerance):
    lines = [f'{name} diagnose (tolerance {tolerance}):']
    if not diagnosis['frames_over'] and not diagnosis['cadence']:
        lines.append('  clean')
        return lines
    for row in diagnosis['frames_over']:
        lines.append(
            f"  pixel frame {row['frame']}: worst {row['worst']} ({row['kind']})"
            f"; vs prev/next {row['worst_vs_prev']}/{row['worst_vs_next']}"
            f"; change pts port/ds {row['changed_points_port']}/{row['changed_points_ds']}"
        )
    for row in diagnosis['cadence']:
        if row['side'] == 'ds_only':
            skip = '; skipped intermediate (no port frame matches)' if row['skipped_intermediate'] else ''
            lines.append(
                f"  cadence ds-only {row['frame']}: {row['changed_points']} pts{skip}"
            )
        else:
            lines.append(
                f"  cadence port-only {row['frame']}: {row['changed_points']} pts ({row['kind']})"
            )
    return lines


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('capture')
    parser.add_argument('melon')
    parser.add_argument('--tolerance', type=int, default=1)
    parser.add_argument('--upper-tolerance', type=int,
                        help='tolerance for the upper screen only (Architecture §2.3 accepts GPU-native 3D edges)')
    parser.add_argument('--screens', choices=('both', 'upper', 'lower'), default='both',
                        help='which screens --check evaluates for pixels and cadence '
                             '(Stage D 2D gates use lower; upper 3D edges stay under §2.3)')
    parser.add_argument('--offset', type=int, help='known reference frame at the start of the port capture')
    parser.add_argument('--check', action='store_true', help='fail on pixel or frame cadence differences')
    parser.add_argument('--diagnose', action='store_true',
                        help='print per-frame early/late/content classification for residuals')
    parser.add_argument('--json')
    args = parser.parse_args()
    if not 0 <= args.tolerance <= 31:
        parser.error('--tolerance must be between 0 and 31')
    if args.upper_tolerance is None:
        args.upper_tolerance = args.tolerance
    elif not 0 <= args.upper_tolerance <= 31:
        parser.error('--upper-tolerance must be between 0 and 31')
    if args.offset is not None and args.offset < 0:
        parser.error('--offset must be nonnegative')
    if args.check and args.offset is None:
        parser.error('--check requires an independently identified --offset')
    check_screens = ((0, 1) if args.screens == 'both'
                     else (SCREEN_INDEX[args.screens],))
    try:
        if args.json and Path(args.json).exists() and any(
            Path(args.json).samefile(path) for path in (args.capture, args.melon)
        ):
            raise ValueError('JSON report aliases an input capture')
        port = port_frames(args.capture)
        off = args.offset
        if off is not None:
            aligned, total = melon_frames(args.melon, off, len(port))
        else:
            ds, total = melon_frames(args.melon)
            if total < len(port):
                raise ValueError('reference is shorter than the port capture')
            step = max(1, len(port) // 60)
            off = min(range(total - len(port) + 1), key=lambda offset: sum(
                mean(port[f][s], ds[f + offset][s])
                for f in range(0, len(port), step) for s in range(2)
            ))
            aligned = ds[off:off + len(port)]
    except (OSError, ValueError) as error:
        parser.error(str(error))
    rows = []
    for f in range(len(port)):
        rows.append([worst(port[f][s], aligned[f][s]) for s in range(2)])
    limits = (args.upper_tolerance, args.tolerance)
    report = {'port_frames': len(port), 'ds_frames': total, 'offset': off, 'tolerance': args.tolerance,
              'upper_tolerance': args.upper_tolerance, 'screens': args.screens,
              'alignment': 'explicit' if args.offset is not None else 'best_fit',
              'frames_over_tolerance': [f for f, r in enumerate(rows)
                                       if any(r[s] > limits[s] for s in check_screens)],
              'worst': rows}
    for s, name in enumerate(SCREEN_NAMES):
        pc, dc = changes(port, s), changes(aligned, s)
        report[name + '_changes_port'] = pc
        report[name + '_changes_ds'] = dc
        report[name + '_port_only'] = sorted(set(pc) - set(dc))
        report[name + '_ds_only'] = sorted(set(dc) - set(pc))
    if args.diagnose or args.json:
        report['diagnosis'] = {}
        for s in check_screens:
            name = SCREEN_NAMES[s]
            tol = limits[s]
            report['diagnosis'][name] = diagnose_screen(port, aligned, s, tol)
    if args.screens == 'both' and args.upper_tolerance != args.tolerance:
        tol_label = f"upper>{args.upper_tolerance} or lower>{args.tolerance}"
    elif args.screens == 'upper':
        tol_label = f"upper>{args.upper_tolerance}"
    elif args.screens == 'lower':
        tol_label = f"lower>{args.tolerance}"
    else:
        tol_label = str(args.tolerance)
    print(f"offset {off} (DS frame {off} of the dump is the capture's first); "
          f"{len(report['frames_over_tolerance'])} of {len(port)} frames over {tol_label}")
    for name in SCREEN_NAMES:
        port_only, ds_only = report[name + '_port_only'], report[name + '_ds_only']
        print(f"{name}: {len(port_only)} port-only changes, {len(ds_only)} reference-only changes "
              f"(first frames: {port_only[:3]} and {ds_only[:3]})")
    if args.diagnose:
        for s in check_screens:
            name = SCREEN_NAMES[s]
            for line in format_diagnosis(name, report['diagnosis'][name], limits[s]):
                print(line)
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=1) + '\n')
    check_names = ('upper', 'lower') if args.screens == 'both' else (args.screens,)
    cadence_differs = any(report[name + suffix] for name in check_names
                          for suffix in ('_port_only', '_ds_only'))
    return int(args.check and (bool(report['frames_over_tolerance']) or cadence_differs))


if __name__ == '__main__':
    sys.exit(main())
