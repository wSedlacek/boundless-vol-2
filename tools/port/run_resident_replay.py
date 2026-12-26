#!/usr/bin/env python3
"""Run one isolated resident replay, archive evidence, and restore its controls."""

import argparse
from contextlib import contextmanager
from datetime import datetime
import json
import re
from pathlib import Path
import shutil
import signal
import sys

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'build'
PROFILE_REL = '3ds/pokebw-3ds/black2-dev'
PROFILE = Path.home() / 'Library/Application Support/Azahar/sdmc' / PROFILE_REL
FILES = ('save.sav', 'input-script.txt', 'capture.txt', 'clock.txt', 'remaster.txt', 'options.txt', 'settings.bin',
         'telemetry.otel.bin', 'telemetry_prev.otel.bin', 'telemetry.otel.jsonl', 'telemetry_prev.otel.jsonl',
         'capture.raw', 'capture.raw.trace.tsv')

sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from tools.workspace import sha256_file  # noqa: E402
import otel_tool  # noqa: E402
import run_azahar_test  # noqa: E402


@contextmanager
def preserve_controls(replay, backup):
    for name in FILES:
        path = replay / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f'replay control must be a regular file: {path}')
    for name in FILES:
        if (replay / name).exists():
            shutil.copy2(replay / name, backup / name)
    try:
        yield
    finally:
        for name in FILES:
            path = replay / name
            if (backup / name).exists():
                shutil.copy2(backup / name, path)
            else:
                path.unlink(missing_ok=True)


def digest(path):
    return sha256_file(path) if path.exists() else None


def interrupted(signum, _frame):
    raise SystemExit(128 + signum)


def validate_presentation_trace(path):
    """Never accept a truncated diagnostic buffer as complete replay evidence."""
    with Path(path).open() as stream:
        header = stream.readline()
        match = re.match(r'# first_vblank=(\d+) records=(\d+) capacity=(\d+);', header)
        if not match:
            raise ValueError('capture trace has no valid bounded-buffer header')
        first, records, capacity = map(int, match.groups())
        if not capacity or records > capacity:
            raise ValueError('capture trace overflowed; shorten the capture window')
        columns = stream.readline().rstrip('\n').split('\t')
        if len(columns) != 10 or columns[0] != 'tick':
            raise ValueError('capture trace has an invalid column header')
        rows = [line.rstrip('\n').split('\t') for line in stream]
        if len(rows) != records or any(len(row) != 10 or any(not value.isdigit() for value in row) for row in rows):
            raise ValueError('capture trace contains incomplete records')
        return {'first_vblank': first, 'records': records, 'capacity': capacity}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--binary', type=Path, default=BUILD / 'project/black2/resident-debug/black2-resident.3dsx')
    parser.add_argument('--save', type=Path, required=True)
    parser.add_argument('--script', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True, help='new directory beneath build/')
    parser.add_argument('--clock', help='controlled civil time YYYY-MM-DD-HH-MM, advances on game frames')
    parser.add_argument('--canonical', action='store_true', help='original DS view and pacing for reference tests')
    parser.add_argument('--options', type=Path, help='explicit options.txt fixture')
    parser.add_argument('--remaster', type=Path, help='explicit remaster.txt fixture')
    parser.add_argument('--capture-from', type=int)
    parser.add_argument('--capture-count', type=int)
    parser.add_argument('--screenshot', action='store_true')
    parser.add_argument('--gdb-port', type=int, help='enable the debugger for this isolated replay')
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        '--window-mode',
        choices=('hidden', 'background', 'visible'),
        help='how to display Azahar: hidden (no window, default), background (unfocused window), or visible',
    )
    mode_group.add_argument('--hidden', action='store_true', help='run Azahar completely hidden with no visible window (default)')
    mode_group.add_argument('--background', action='store_true', help='run Azahar in a background window without stealing focus')
    mode_group.add_argument('--visible', action='store_true', help='show Azahar in a normal foreground window')
    parser.add_argument('--window-scale', type=float, help='scale factor for the 3DS 400x480 dual-screen window')
    parser.add_argument('--timeout', type=int, default=240)
    args = parser.parse_args()
    if args.window_scale is not None and args.window_scale <= 0:
        parser.error('--window-scale must be positive')
    if args.window_mode:
        window_mode = args.window_mode
    elif args.visible:
        window_mode = 'visible'
    elif args.background:
        window_mode = 'background'
    else:
        window_mode = 'hidden'
    expected_binary = BUILD / 'project/black2/resident-debug/black2-resident.3dsx'
    if args.binary.resolve() != expected_binary.resolve() or not args.binary.is_file():
        parser.error('this runner uses the Black 2 resident-debug binary and isolated Black 2 profile')
    output = args.output.resolve()
    if not output.is_relative_to(BUILD.resolve()) or output == BUILD.resolve():
        parser.error('--output must be a new directory beneath build/')
    if args.clock:
        try:
            civil = datetime.strptime(args.clock, '%Y-%m-%d-%H-%M')
            if civil.strftime('%Y-%m-%d-%H-%M') != args.clock or not 2000 <= civil.year <= 2099:
                raise ValueError()
        except ValueError:
            parser.error('--clock must be a valid YYYY-MM-DD-HH-MM in 2000..2099')
    if (args.capture_from is None) != (args.capture_count is None):
        parser.error('--capture-from and --capture-count are required together')
    if args.capture_from is not None and (args.capture_from < 0 or not 1 <= args.capture_count <= 300):
        parser.error('capture start must be nonnegative and count in 1..300 (runtime reservation limit)')
    if args.gdb_port is not None and not 1 <= args.gdb_port <= 65535:
        parser.error('--gdb-port must be in 1..65535')
    if args.save.stat().st_size != 512 * 1024 or not args.script.is_file():
        parser.error('a 512 KiB save image and an existing script are required')
    output.mkdir(parents=True, exist_ok=False)
    report = {'scope': 'isolated Black 2 resident replay', 'isolated_sandbox': True,
              'binary_sha256': digest(args.binary), 'save_sha256': digest(args.save),
              'script_sha256': digest(args.script), 'canonical': args.canonical,
              'clock': args.clock, 'window_mode': window_mode, 'result': 'running'}
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    original = digest(PROFILE / 'save.sav')
    try:
        with run_azahar_test.azahar_sandbox(
            profile_rel=PROFILE_REL,
            window_scale=args.window_scale,
        ) as sandbox:
            replay = sandbox.replay_dir(PROFILE_REL)
            shutil.copyfile(args.save, replay / 'save.sav')
            shutil.copyfile(args.script, replay / 'input-script.txt')
            (replay / 'remaster.txt').write_text('filter nearest\nwide ' + ('off' if args.canonical else 'on') +
                                                 ('\nfps60 off\nlag 0\n' if args.canonical else '\nfps60 on\n'))
            (replay / 'options.txt').write_text('smooth3d ' + ('0' if args.canonical else '2') + '\n')
            if args.options:
                shutil.copyfile(args.options, replay / 'options.txt')
            if args.remaster:
                shutil.copyfile(args.remaster, replay / 'remaster.txt')
            if args.clock:
                (replay / 'clock.txt').write_text(args.clock + '\n')
            if args.capture_from is not None:
                (replay / 'capture.txt').write_text(f'{args.capture_from} {args.capture_count}\n')
            try:
                with run_azahar_test.launched_azahar(
                    args.binary.resolve(),
                    gdb_port=args.gdb_port,
                    window_mode=window_mode,
                    env=sandbox.env,
                ) as pid:
                    run_azahar_test.wait_for_log_marker(
                        pid,
                        replay / 'telemetry.otel.bin',
                        b'[script] done',
                        args.timeout,
                        previous=None,
                    )
                    if args.screenshot:
                        run_azahar_test.capture_window(args.binary.resolve(), output / 'final.png', pid=pid)
            finally:
                for name in ('telemetry.otel.bin', 'telemetry.otel.jsonl', 'capture.raw', 'capture.raw.trace.tsv',
                             'save.sav', 'input-script.txt', 'capture.txt', 'clock.txt', 'remaster.txt',
                             'options.txt', 'settings.bin'):
                    if (replay / name).is_file():
                        shutil.copy2(replay / name, output / name)
            if args.capture_count is not None and (
                    not (output / 'capture.raw').exists() or
                    (output / 'capture.raw').stat().st_size != args.capture_count * 64 * 48 * 2 * 2):
                raise ValueError('capture did not finish before script end; append idle frames to the script')
            if args.capture_count is not None:
                report['presentation_trace'] = validate_presentation_trace(output / 'capture.raw.trace.tsv')
            if args.clock:
                otel_bin = output / 'telemetry.otel.bin'
                otel_src = otel_bin.read_bytes() if otel_bin.is_file() else (output / 'telemetry.otel.jsonl').read_text(errors='ignore')
                if f'[script] replay clock {args.clock}' not in otel_tool.extract_searchable_log_text(otel_src):
                    raise ValueError('the runtime did not enable the requested replay clock')
            report['result'] = 'pass'
    finally:
        report['regular_save_preserved'] = digest(PROFILE / 'save.sav') == original
        if report['result'] == 'running':
            report['result'] = 'fail'
        (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        if not report['regular_save_preserved']:
            raise RuntimeError('the regular profile save changed during the isolated replay')
    print(f'Replay evidence: {output} (isolated sandbox cleaned up)')


if __name__ == '__main__':
    main()
