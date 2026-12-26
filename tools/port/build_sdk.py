#!/usr/bin/env python3
"""Build the SDK/HAL, game core or native resident 3DS executable against the selected pokebw2 pin."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from bootstrap import ROOT
from prepare_project import sync_prepared_tree, load_compat_manifest, resolve_local_3d_bgs, PATCHES, PROJECT_FILES
from toolchain import toolchain, VERSIONS, undefined_symbols
from tools.workspace import ccache_env_for_build, default_jobs as _workspace_default_jobs, sha256_file, stage_file


def resolve_build_games(game: str | None, compat: str | None) -> list[str]:
    """Resolve target game list; --compat defaults to its manifest's game instead of 'both'."""
    if game is not None:
        return list(VERSIONS) if game == 'both' else [game]
    if compat is not None:
        spec = load_compat_manifest(compat)
        compat_game = spec.get('game')
        if compat_game in VERSIONS:
            return [compat_game]
    return list(VERSIONS)


def default_jobs() -> int:
    return _workspace_default_jobs()


def resolve_git_commit() -> str:
    """Resolve the short git commit SHA of this repository for build/telemetry versioning."""
    try:
        sha = subprocess.check_output(
            ['git', '-C', str(ROOT), 'rev-parse', '--short', 'HEAD'],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        if sha:
            return sha
    except (OSError, subprocess.SubprocessError):
        pass
    return 'unknown'


def _stage_artifact(source: Path, target: Path) -> str:
    digest = sha256_file(source)
    if target.is_file() and not target.is_symlink():
        info = target.stat()
        if info.st_nlink == 1 and info.st_mode == source.stat().st_mode and sha256_file(target) == digest:
            return digest
    stage_file(source, target)
    if sha256_file(target) != digest:
        raise ValueError(f'Staged artifact differs from {source}')
    return digest


def build(game, jobs=None, stage='resident', debug=False, compat=None, clean=False, local_3d_bgs=False, public_release=False):
    started = time.monotonic()
    jobs = default_jobs() if jobs is None else jobs
    lock = json.loads((ROOT / 'upstream.lock').read_text())
    env, packages = toolchain(lock)
    compat_spec = load_compat_manifest(compat) if compat else None
    local_3d_src = resolve_local_3d_bgs(compat, local_3d_bgs=local_3d_bgs) if compat else None
    out_game_dir = f'{game}-{compat}' if compat else game
    stage_dir = stage + '-debug' if debug else stage
    output = ROOT / 'build/project' / out_game_dir / stage_dir
    output.mkdir(parents=True, exist_ok=True)
    workspace = ROOT / 'build/workspaces' / out_game_dir / stage_dir
    git_commit = resolve_git_commit()
    livesync_default = not public_release
    report = {'schema': 1, 'game': game, 'game_version': VERSIONS[game],
              'compat': compat,
              'git_commit': git_commit,
              'local_3d_bgs': local_3d_src is not None,
              'livesync_autostart_default': livesync_default,
              'lock_sha256': sha256_file(ROOT / 'upstream.lock'),
              'builder_sha256': sha256_file(Path(__file__)),
              'source_commit': lock['sources']['pokebw2']['commit'],
              'port_commit': lock['sources']['ezequiel']['commit'],
              'toolchain_packages': packages,
              'scope': ('native resident 3DS application' if stage == 'resident'
                        else f'pinned {stage} libraries; not a game executable'),
              'build': 'running', 'debug': debug, 'clean': clean,
              'runtime_tested': False, 'physical_hardware_tested': False,
              'patch_sha256': {p: sha256_file(ROOT / p) for p in PATCHES},
              'project_files_sha256': {p: sha256_file(ROOT / p) for p in PROJECT_FILES}}
    if compat_spec is not None:
        report['compat_version'] = compat_spec.get('version')
        report['compat_manifest_sha256'] = sha256_file(ROOT / compat_spec['manifest_path'])
        report['compat_patch_sha256'] = {p: sha256_file(ROOT / p) for p in compat_spec['patches']}
        report['compat_files_sha256'] = {
            p: sha256_file((local_3d_src if (local_3d_src is not None and dest == 'port/game/src/bb2_battle_ext.c') else (ROOT / p)))
            for p, dest in compat_spec['files'].items()
        }
    report_path = output / 'report.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')

    sync_t0 = time.monotonic()
    sync_info = sync_prepared_tree(workspace, compat=compat, clean=clean, local_3d_bgs=local_3d_bgs)
    sync_sec = round(time.monotonic() - sync_t0, 2)
    source = workspace
    env = ccache_env_for_build(
        source,
        compilers=('arm-none-eabi-gcc', 'arm-none-eabi-g++'),
        env=env,
    )
    bg_tag = ', 3D BGs=local' if local_3d_src is not None else ''
    print(
        f'{game}: synced {stage_dir} ({sync_info["mode"]}, {sync_info["changed_files"]} file(s), {sync_sec}s{bg_tag}); '
        f'compiling; log: {output / "build.log"}',
        flush=True,
    )
    with (output / 'build.log').open('w') as log:
        ls_stamp = source / 'port/build/3ds/.livesync_default'
        want_ls = '1' if livesync_default else '0'
        if not ls_stamp.is_file() or ls_stamp.read_text(encoding='utf-8').strip() != want_ls:
            for obj in (source / 'port/build/3ds').rglob('*port_options.o'):
                obj.unlink(missing_ok=True)
            ls_stamp.parent.mkdir(parents=True, exist_ok=True)
            ls_stamp.write_text(want_ls + '\n', encoding='utf-8')
        common = [
            'TARGET=3ds',
            f'GAME_VERSION={VERSIONS[game]}',
            f'PORT_GIT_COMMIT={git_commit}',
            f'PORT_LIVESYNC_DEFAULT={want_ls}',
            f'-j{jobs}',
        ]
        if debug:
            common.append('PORT_DEBUG=1')
        commands = [['make', '-C', str(source / 'port'), 'gen', *common]]
        commands += [['make', '-C', str(source / 'port' / name), *common]
                     for name in ('nitro', 'nnsys', 'twl', 'libs')]
        if stage in ('core', 'resident'):
            commands.append(['make', '-C', str(source / 'port/game'), *common])
        if stage == 'resident':
            commands.append(['make', '-C', str(source / 'port/game'), 'resident-program', *common])
        code = 0
        for command in commands:
            code = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
            if code:
                break
    log_lines = (output / 'build.log').read_text(errors='replace').splitlines()
    warnings = sum('warning:' in line.lower() for line in log_lines)
    code = code or int(warnings > 0)
    report.update(
        build='pass' if code == 0 else 'fail',
        exit_code=code,
        sync_mode=sync_info['mode'],
        changed_files=sync_info['changed_files'],
        sync_seconds=sync_sec,
        elapsed_seconds=round(time.monotonic() - started, 2),
    )
    report['warning_lines'] = warnings
    if code:
        diagnostics = [l for l in log_lines if re.search(r'(?i)\b(?:warning|error):|undefined reference|\*\*\*', l)]
        print('\n'.join((diagnostics or log_lines)[-40:]), file=sys.stderr)
    report['archives'] = {}
    if code == 0:
        for archive in (source / 'port/build/3ds').rglob('*.a'):
            relative = archive.relative_to(source / 'port/build/3ds')
            target = output / relative
            report['archives'][str(relative)] = _stage_artifact(archive, target)
        if stage == 'resident':
            program = 'Black-And-White-2-3DS-resident'
            for suffix in ('3dsx', 'elf', 'smdh'):
                binary = source / f'port/build/3ds/game/{program}.{suffix}'
                if suffix == 'smdh':
                    binary = source / 'port/build/3ds/game/Black-And-White-2-3DS.smdh'
                target = output / f'{game}-resident.{suffix}'
                report[suffix + '_sha256'] = _stage_artifact(binary, target)
            nm = Path(env['DEVKITARM']) / 'bin/arm-none-eabi-nm'
            required, weak = undefined_symbols(subprocess.check_output(
                [str(nm), '--undefined-only', str(output / f'{game}-resident.elf')],
                text=True))
            report['undefined_symbols'] = required
            report['undefined_weak_symbols'] = weak
            definitions = subprocess.check_output(
                [str(nm), '--defined-only', str(output / f'{game}-resident.elf')],
                text=True)
            symbol_types = {fields[2]: fields[1] for line in definitions.splitlines()
                            if len(fields := line.split()) == 3}
            # Optional caches must use real platform budgets, not the SDK's
            # weak unlimited-room fallback. An executable can link cleanly
            # while retaining that fallback and then exhaust its gameplay heap.
            report['platform_overrides'] = {
                name: symbol_types.get(name, 'missing') for name in ('NitroPort_HeapFree',)
            }
            if not debug:
                from build_artifact import scan_forbidden_release_elf
                elf_path = output / f'{game}-resident.elf'
                bad_syms, bad_strs = scan_forbidden_release_elf(elf_path, symbol_types.keys())
                report['forbidden_debug_symbols'] = bad_syms
                report['forbidden_debug_strings'] = bad_strs
            else:
                bad_syms, bad_strs = [], []
            if required or any(kind != 'T' for kind in report['platform_overrides'].values()) or bad_syms or bad_strs:
                code = 1
                report.update(build='fail', exit_code=code)
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    print(f'{game}: {stage} {report["build"]} in {report["elapsed_seconds"]}s; {report_path}', flush=True)
    return code == 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--game',
        choices=[*VERSIONS, 'both'],
        default=None,
        help="game version to build (default: compat manifest's game with --compat, else both)",
    )
    parser.add_argument(
        '--jobs',
        type=int,
        default=default_jobs(),
        help='parallel make jobs (default: CPU count)',
    )
    parser.add_argument(
        '--stage',
        choices=['sdk', 'core', 'resident'],
        default='resident',
        help='build stage (default: resident)',
    )
    parser.add_argument('--debug', action='store_true', help='build the resident replay app in a separate directory')
    parser.add_argument('--compat', default=None, help='isolated compatibility package under compat/<name>/')
    parser.add_argument('--clean', action='store_true', help='wipe persistent build workspace before compiling')
    parser.add_argument(
        '--local-3d-bgs',
        action='store_true',
        default=os.environ.get('BOUNDLESS_LOCAL_3D_BGS') == '1',
        help='local-only build: overlay untracked patches/local/bb2_battle_bg_3d.c for 3D battle backgrounds',
    )
    parser.add_argument(
        '--public-release',
        action='store_true',
        default=os.environ.get('PUBLIC_RELEASE') == '1',
        help='public release build: keep LiveSync autostart OFF by default (local builds default it ON)',
    )
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    if args.debug and args.stage != 'resident':
        parser.error('--debug requires --stage resident')
    games = resolve_build_games(args.game, args.compat)
    results = [
        build(
            game,
            args.jobs,
            args.stage,
            args.debug,
            compat=args.compat,
            clean=args.clean,
            local_3d_bgs=args.local_3d_bgs,
            public_release=args.public_release,
        )
        for game in games
    ]
    raise SystemExit(0 if all(results) else 1)
