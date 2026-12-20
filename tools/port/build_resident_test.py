#!/usr/bin/env python3
"""Link the real resident compositor into an isolated 3DS pixel-oracle application.

Uses verified SDK archives from make game/make sdk; no game source or ROM assets are linked.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from bootstrap import ROOT
import sys as _sys; _root = str(Path(__file__).resolve().parents[2]); (_root in _sys.path or _sys.path.insert(0, _root))
from tools.workspace import resolve_upstream_dir
from build_baseline import toolchain, undefined_symbols
from import_ezequiel import execute
from prepare_project import PATCHES, PROJECT_FILES, apply_patch, resident_place

TEST_ONLY_PATCHES = {'patches/port/0007-resident-capture-and-lifecycle.patch',
                     'patches/port/0008-resident-3ds-runtime-and-threading.patch',
                     'patches/port/0009-resident-pica200-compositor-and-3d.patch'}


def dependencies(lock, packages):
    for stage in ('resident', 'app', 'sdk', 'core'):
        directory = ROOT / 'build/project/black2' / stage
        path = directory / 'report.json'
        if not path.exists():
            continue
        report = json.loads(path.read_text())
        if report['build'] != 'pass' or report['source_commit'] != lock['sources']['pokebw2']['commit']:
            continue
        if report['port_commit'] != lock['sources']['ezequiel']['commit'] or report['toolchain_packages'] != packages:
            continue
        old = report['patch_sha256']
        if not isinstance(old, dict) or set(PATCHES) - set(old) - TEST_ONLY_PATCHES:
            continue
        if any(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != value for p, value in old.items()):
            continue
        if any(hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != value
               for p, value in report.get('project_files_sha256', {}).items()):
            continue
        archives = {name: sha for name, sha in report['archives'].items() if name != 'game/libbw2.a'}
        for name, sha in archives.items():
            if hashlib.sha256((directory / name).read_bytes()).hexdigest() != sha:
                raise ValueError('SDK archive drift: ' + name)
        if len(archives) != 10:
            continue
        return directory, archives
    raise ValueError('No compatible SDK artifacts: run make sdk first')


def main():
    lock = json.loads((ROOT / 'upstream.lock').read_text())
    env, packages = toolchain(lock)
    deps, archives = dependencies(lock, packages)
    output = ROOT / 'build/resident-test'
    output.mkdir(parents=True, exist_ok=True)
    fixture = ROOT / '3ds_port/game/tests/resident_smoke.c'
    report = {'schema': 1, 'build': 'running', 'scope': 'isolated GPU oracle, not the game renderer',
              'source_commit': lock['sources']['pokebw2']['commit'],
              'port_commit': lock['sources']['ezequiel']['commit'], 'toolchain_packages': packages,
              'resident_backend_commit': lock['sources']['platinum']['commit'],
              'sdk_archives': archives, 'patch_sha256': {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                                                       for p in PATCHES},
              'fixture_sha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
              'runtime_tested': False, 'physical_hardware_tested': False}
    build_id = hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    report['build_id'] = build_id
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    spec = lock['sources']['ezequiel']
    components = [None, *spec['components']]
    reference = resolve_upstream_dir('ezequiel')
    with tempfile.TemporaryDirectory(dir=output, prefix='source-') as temporary:
        source = Path(temporary)
        for component in components:
            execute(ROOT, reference, 'check', component)
            selected = spec if component is None else spec['components'][component]
            manifest = json.loads((ROOT / selected['manifest']).read_text())
            for entry in manifest['files']:
                target = source / entry['source']
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / entry['destination'], target)
        # Platinum's resident renderer where the project build places it, then the port's patches (as
        # prepare_project does: 0009 adapts the resident files to Black 2's nitro layer).
        resident = lock['sources']['platinum']
        execute(ROOT, resolve_upstream_dir('platinum'), 'check', project='platinum')
        manifest = json.loads((ROOT / resident['manifest']).read_text())
        for entry in manifest['files']:
            place = resident_place(entry['destination'])
            if place is not None:
                target = source / place
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / entry['destination'], target)
        for patch in PATCHES:
            if patch.startswith('patches/port/'):
                apply_patch(source, ROOT / patch)
        for original, destination in PROJECT_FILES.items():
            target = source / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / original, target)
        port = source / 'port'
        compiler = Path(env['DEVKITARM']) / 'bin/arm-none-eabi-gcc'
        flags = ['-std=gnu99', '-O2', '-g', '-fgnu89-inline', '-fno-strict-aliasing', '-fwrapv',
                 '-fno-short-enums', '-fshort-wchar', '-fsigned-char', '-ffunction-sections',
                 '-march=armv6k', '-mtune=mpcore', '-mfpu=vfp', '-mfloat-abi=hard', '-mtp=soft',
                 '-D__3DS__', '-DSDK_PORT_3DS', '-DPORT_DEBUG=0', '-DPORT_RENDER_TEST=1',
                 '-I' + str(port / 'nitro/include'), '-I' + str(port / 'game/app'),
                 '-I' + str(Path(env['DEVKITPRO']) / 'libctru/include')]
        objects = []
        with (output / 'build.log').open('w') as log:
            def run(command):
                subprocess.run(list(map(str, command)), env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
            # The resident pipeline's renderer and compositor, built as the game's Makefile builds them
            # (resident/, resident_bw2.h forced into the PICA backend).
            resident_flags = ['-I' + str(port / 'game/resident')]
            for name in ('port_gx3d_pica', 'port_pica_abi', 'port_compose_pica'):
                target = source / (name + '.o')
                own_flags = [f for f in flags if f != '-fno-short-enums'] + ['-fshort-enums'] if name == 'port_pica_abi' else flags
                extra = ['-include', 'resident_bw2.h'] if name == 'port_gx3d_pica' else []
                run([compiler, *own_flags, *resident_flags, *extra, '-c', port / f'game/resident/{name}.c', '-o', target])
                objects.append(target)
            target = source / 'resident_smoke.o'
            run([compiler, *resident_flags, *flags, f'-DTEST_BUILD_ID="{build_id}"', '-c', fixture, '-o', target])
            objects.append(target)
            shader = source / 'gx3d_passthrough.shbin'
            run([Path(env['DEVKITPRO']) / 'tools/bin/picasso', '-o', shader,
                 *[port / f'game/resident/{name}.v.pica'
                   for name in ('gx3d_passthrough', 'gx3d_shadow_cast', 'gx3d_shadow_recv')]])
            assembly = source / 'shader.s'
            with assembly.open('w') as stream:
                subprocess.run([str(Path(env['DEVKITPRO']) / 'tools/bin/bin2s'), shader.name], cwd=source,
                               stdout=stream, stderr=log, env=env, check=True)
            target = source / 'shader.o'
            run([Path(env['DEVKITARM']) / 'bin/arm-none-eabi-as', assembly, '-o', target])
            objects.append(target)
            elf = output / 'resident-test.elf'
            run([compiler, *flags, '-Wl,--gc-sections', '-specs=3dsx.specs', *objects,
                 '-L' + str(Path(env['DEVKITPRO']) / 'libctru/lib'), '-lcitro3d', '-lctru',
                 '-Wl,--start-group', *[deps / name for name in archives], '-Wl,--end-group',
                 '-lcitro3d', '-lctru', '-lm', '-o', elf])
            required, weak = undefined_symbols(subprocess.check_output(
                [str(Path(env['DEVKITARM']) / 'bin/arm-none-eabi-nm'), '--undefined-only', str(elf)], text=True))
            if required:
                raise ValueError('Unresolved services: ' + str(required))
            smdh = output / 'resident-test.smdh'
            run([Path(env['DEVKITPRO']) / 'tools/bin/smdhtool', '--create', 'Resident GPU check',
                 'Isolated compositor pixel oracle', 'pokebw-3ds',
                 Path(env['DEVKITPRO']) / 'libctru/default_icon.png', smdh])
            binary = output / 'resident-test.3dsx'
            run([Path(env['DEVKITPRO']) / 'tools/bin/3dsxtool', elf, binary, '--smdh=' + str(smdh)])
        report.update(build='pass', undefined_symbols=required, undefined_weak_symbols=weak,
                      binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest())
        (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        print(f'Built {binary}; build ID {build_id}; runtime oracle not yet run')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        path = ROOT / 'build/resident-test/report.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        report = json.loads(path.read_text()) if path.exists() else {}
        report.update(build='fail', error=str(error), runtime_tested=False)
        path.write_text(json.dumps(report, indent=2) + '\n')
        raise SystemExit(f'Resident test build failed; inspect {path.parent / "build.log"}')
