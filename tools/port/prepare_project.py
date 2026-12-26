#!/usr/bin/env python3
"""Prepare a disposable pinned game/SDK tree with our imported port and reviewed patches.

The fetched game checkout, input ROMs and repository sources are never rewritten.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

from bootstrap import ROOT
from import_ezequiel import execute
from tools.workspace import (
    find_local_patch_file,
    global_store_dir,
    prune_lru,
    resolve_upstream_dir,
    search_roots,
    sha256_file,
)


def resolve_local_3d_bgs(compat: str | None, *, local_3d_bgs: bool | None = None) -> Path | None:
    """Resolve gitignored `patches/local/bb2_battle_bg_3d.c` when explicitly enabled for local 3DS builds."""
    enabled = (
        local_3d_bgs if local_3d_bgs is not None
        else os.environ.get('BOUNDLESS_LOCAL_3D_BGS') == '1'
    )
    if not enabled or not compat:
        return None
    if compat != 'boundless-b2':
        spec = load_compat_manifest(compat)
        if 'boundless-b2' not in spec.get('lineage', ()):
            return None
    path = find_local_patch_file('bb2_battle_bg_3d.c')
    if path is None:
        raise FileNotFoundError(
            'LOCAL_3D_BGS=1 requires untracked patches/local/bb2_battle_bg_3d.c'
        )
    for base in search_roots(ROOT):
        if path.is_relative_to((base / 'patches' / 'local').resolve()):
            res = subprocess.run(
                ['git', 'ls-files', '--error-unmatch', str(path)],
                cwd=base,
                capture_output=True,
            )
            if res.returncode == 0:
                raise ValueError('Refusing to load a tracked patches/local/bb2_battle_bg_3d.c')
            return path
    raise ValueError('Local 3D backdrop source must live under ignored patches/local/')

# Current message-ID generation expands JSON-backed text and facility data across res/.
# Export the complete pinned inputs rather than depending on the older port's ID cache.
SOURCE_PATHS = ('src', 'include', 'lib', 'config', 'generated', 'tools', 'res')
CODE_SOURCE_PATHS = ('src', 'include', 'lib', 'config', 'generated', 'tools')
PATCHES = ('patches/pokebw2/0001-sdk-native-3ds-port.patch',
           'patches/pokebw2/0002-game-core-runtime-save-and-qol.patch',
           'patches/pokebw2/0003-wide-layout-header-and-options-menu.patch',
           'patches/pokebw2/0004-wide-title-intro-and-hd-fmv.patch',
           'patches/pokebw2/0005-wide-field-menus-dialogue-and-banners.patch',
           'patches/pokebw2/0006-wide-encounters-transitions-and-cutins.patch',
           'patches/pokebw2/0007-wide-battle-hud-and-messages.patch',
           'patches/pokebw2/0008-wide-party-bag-summary-and-box.patch',
           'patches/pokebw2/0009-wide-pokedex.patch',
           'patches/pokebw2/0010-wide-trainer-card-map-and-offline-apps.patch',
           'patches/pokebw2/0011-wide-facilities-demos-and-tournaments.patch',
           'patches/pokebw2/0012-wide-comm-and-wifi-uis.patch',
           'patches/pokebw2/0013-ui-themes-b2w2-and-accent.patch',
           'patches/pokebw2/0014-livesync-and-linkroom.patch',
           'patches/pokebw2/0015-native-mystery-gift-and-gts.patch',
           'patches/pokebw2/0016-sdk-compiler-diagnostics.patch',
           'patches/pokebw2/0017-original-memory-safety-fixes.patch',
           'patches/pokebw2/0018-game-compiler-diagnostics.patch',
           'patches/port/0001-build-and-pak-system.patch',
           'patches/port/0002-nitro-platform-fs-os-options.patch',
           'patches/port/0003-nitro-2d-renderer-and-upscaling.patch',
           'patches/port/0004-nitro-3d-geometry-engine.patch',
           'patches/port/0005-widescreen-layout-and-wideart.patch',
           'patches/port/0006-single-edition-app-start.patch',
           'patches/port/0007-resident-capture-and-lifecycle.patch',
           'patches/port/0008-resident-3ds-runtime-and-threading.patch',
           'patches/port/0009-resident-pica200-compositor-and-3d.patch',
           'patches/port/0010-wm-internet-tunnel.patch')
# Platinum's display pipeline (docs/3ds/PIPELINE_PORT.md): where its imports go in the generated tree.
RESIDENT_PLACES = {'3ds_port/game/resident/nitro/port_speed.c': 'port/nitro/src/port_speed.c',
                   '3ds_port/game/resident/nitro/nitro_port_speed.h': 'port/nitro/include/nitro_port_speed.h',
                   '3ds_port/game/resident/nitro/test_speed.c': None}


def resident_place(destination):
    if destination in RESIDENT_PLACES:
        return RESIDENT_PLACES[destination]
    return 'port/game/resident/' + Path(destination).name


PROJECT_FILES = {'3ds_port/nitro/include/nitro_port_build_policy.h':
                 'port/nitro/include/nitro_port_build_policy.h',
                 '3ds_port/nitro/include/nitro_port_fmv.h':
                 'port/nitro/include/nitro_port_fmv.h',
                 '3ds_port/nitro/include/nitro_port_livesync.h':
                 'port/nitro/include/nitro_port_livesync.h',
                 '3ds_port/nitro/src/platform/livesync_proto.c':
                 'port/nitro/src/platform/livesync_proto.c',
                 '3ds_port/nitro/src/platform/livesync_qr.c':
                 'port/nitro/src/platform/livesync_qr.c',
                 '3ds_port/nitro/src/platform/livesync_3ds.c':
                 'port/nitro/src/platform/livesync_3ds.c',
                 '3ds_port/nitro/include/nitro_port_linkroom.h':
                 'port/nitro/include/nitro_port_linkroom.h',
                 '3ds_port/nitro/src/platform/linkroom_proto.c':
                 'port/nitro/src/platform/linkroom_proto.c',
                 '3ds_port/nitro/src/platform/linkroom_3ds.c':
                 'port/nitro/src/platform/linkroom_3ds.c',
                 '3ds_port/nitro/include/nitro_port_online.h':
                 'port/nitro/include/nitro_port_online.h',
                 '3ds_port/nitro/src/platform/online_proto.c':
                 'port/nitro/src/platform/online_proto.c',
                 '3ds_port/nitro/src/platform/online_3ds.c':
                 'port/nitro/src/platform/online_3ds.c',
                 '3ds_port/nitro/include/nitro_port_otel.h':
                 'port/nitro/include/nitro_port_otel.h',
                 '3ds_port/nitro/src/platform/otel_proto.c':
                 'port/nitro/src/platform/otel_proto.c',
                 '3ds_port/nitro/src/platform/otel_3ds.c':
                 'port/nitro/src/platform/otel_3ds.c',
                 '3ds_port/nitro/include/nitro_port_testbed.h':
                 'port/nitro/include/nitro_port_testbed.h',
                 '3ds_port/nitro/src/platform/testbed_proto.c':
                 'port/nitro/src/platform/testbed_proto.c',
                 '3ds_port/nitro/src/platform/testbed_3ds.c':
                 'port/nitro/src/platform/testbed_3ds.c',
                 '3ds_port/nitro/third_party/pl_mpeg.h':
                 'port/nitro/third_party/pl_mpeg.h',
                 '3ds_port/game/resident/port_fmv.c':
                 'port/game/resident/port_fmv.c',
                 'tools/port/replay_clock.h': 'port/game/resident/replay_clock.h'}


def apply_patch(source, patch, include=None):
    # Do not discover/use the containing project's index from this generated tree.
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(source.parent))
    command = ['git', 'apply', '--whitespace=error',
               *(['--include=' + include] if include else []), str(patch)]
    subprocess.run([*command[:2], '--check', *command[2:]], cwd=source, env=env, check=True)
    subprocess.run(command, cwd=source, env=env, check=True)


def load_compat_manifest(compat_name, _seen=None):
    """Load and validate an isolated compatibility package under compat/<name>/.

    Supports optional `"extends": "<parent-id>"` inheritance so 3DS-exclusive
    variants (such as `boundless-vol3`) can layer cleanly on top of
    `boundless-b2` without duplicating patches or C sources.
    """
    if not compat_name or '/' in compat_name or '\\' in compat_name or compat_name in ('.', '..'):
        raise ValueError(f'Invalid compat package name: {compat_name!r}')
    seen = set() if _seen is None else set(_seen)
    if compat_name in seen:
        raise ValueError(f'Circular compat extends chain at {compat_name!r}')
    seen.add(compat_name)
    compat_root = (ROOT / 'compat' / compat_name).resolve()
    manifest_path = compat_root / 'manifest.json'
    if not manifest_path.is_file():
        raise ValueError(f'Missing compat manifest: {manifest_path}')
    data = json.loads(manifest_path.read_text(encoding='utf-8'))

    parent_spec = None
    parent_id = data.get('extends')
    if parent_id is not None:
        parent_spec = load_compat_manifest(parent_id, _seen=seen)

    patches = list(parent_spec['patches']) if parent_spec is not None else []
    for rel in data.get('patches', []):
        p = (compat_root / rel).resolve()
        if not p.is_relative_to(compat_root) or not p.is_file():
            raise ValueError(f'Invalid compat patch path: {rel!r}')
        patches.append(str(p.relative_to(ROOT)))

    post_patches = list(parent_spec.get('post_patches', ())) if parent_spec is not None else []
    for rel in data.get('post_patches', []):
        p = (compat_root / rel).resolve()
        if not p.is_relative_to(compat_root) or not p.is_file():
            raise ValueError(f'Invalid compat post_patch path: {rel!r}')
        post_patches.append(str(p.relative_to(ROOT)))

    shared_root = (ROOT / 'shared').resolve()
    # Map dst -> src so a child compat can cleanly override a parent's destination file if needed.
    dst_to_src = {}
    if parent_spec is not None:
        for orig, dst in parent_spec['files'].items():
            dst_to_src[dst] = orig
    for entry in data.get('files', []):
        rel_src = entry['src']
        if isinstance(rel_src, str) and rel_src.startswith('shared/'):
            src = (ROOT / rel_src).resolve()
            if not src.is_relative_to(shared_root) or not src.is_file():
                raise ValueError(f"Invalid shared compat file path: {rel_src!r}")
        else:
            src = (compat_root / rel_src).resolve()
            if not src.is_relative_to(compat_root) or not src.is_file():
                raise ValueError(f"Invalid compat file path: {rel_src!r}")
        dst = entry['dst']
        if not isinstance(dst, str) or not dst or dst.startswith('/') or '..' in Path(dst).parts:
            raise ValueError(f'Invalid compat destination path: {dst!r}')
        dst_to_src[dst] = str(src.relative_to(ROOT))
    files = {src: dst for dst, src in dst_to_src.items()}

    rel_manifest = str(manifest_path.relative_to(ROOT))
    manifest_paths = (
        (*parent_spec['manifest_paths'], rel_manifest)
        if parent_spec is not None
        else (rel_manifest,)
    )
    lineage = (
        (*parent_spec['lineage'], compat_name)
        if parent_spec is not None
        else (compat_name,)
    )
    return {
        'id': compat_name,
        'extends': parent_id,
        'lineage': lineage,
        'game': data.get('game') or (parent_spec.get('game') if parent_spec else None),
        'version': data.get('version'),
        'content_versions': tuple(data.get('content_versions', [data.get('version')])),
        'manifest_path': rel_manifest,
        'manifest_paths': manifest_paths,
        'patches': tuple(patches),
        'post_patches': tuple(post_patches),
        'files': files,
    }


def ensure_shared_pokebw2_res(commit: str) -> Path:
    """Extract read-only `pokebw2/res/` once per commit into the global store."""
    store_root = global_store_dir('pokebw2-res')
    entry_dir = store_root / commit
    res_dir = entry_dir / 'res'
    ready_stamp = entry_dir / '.ready'
    if ready_stamp.is_file() and res_dir.is_dir():
        try:
            os.utime(entry_dir, None)
        except OSError:
            pass
        return res_dir

    lock_file = store_root / f'.{commit}.lock'
    with lock_file.open('a') as lock_fh:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
        if ready_stamp.is_file() and res_dir.is_dir():
            return res_dir
        staging = Path(tempfile.mkdtemp(prefix=f'.stage-{commit[:12]}-', dir=store_root))
        try:
            with tempfile.TemporaryFile() as archive:
                subprocess.run(
                    ['git', '-C', str(resolve_upstream_dir('pokebw2')), 'archive', commit, 'res'],
                    stdout=archive,
                    check=True,
                )
                archive.seek(0)
                with tarfile.open(fileobj=archive, mode='r:') as tree:
                    tree.extractall(staging, filter='data')
            (staging / '.ready').write_text(f'{commit}\n', encoding='utf-8')
            if entry_dir.exists():
                shutil.rmtree(entry_dir, ignore_errors=True)
            staging.rename(entry_dir)
        except Exception:
            shutil.rmtree(staging, ignore_errors=True)
            raise
        prune_lru(store_root, max_entries=2)
    return res_dir


def _link_shared_res(workspace: Path, commit: str) -> None:
    """Point `workspace/res` at the shared read-only `pokebw2/res/` store for `commit`."""
    shared_res = ensure_shared_pokebw2_res(commit)
    dst = workspace / 'res'
    if dst.is_symlink():
        try:
            if dst.resolve() == shared_res.resolve():
                return
        except OSError:
            pass
        dst.unlink()
    elif dst.exists():
        shutil.rmtree(dst)
    dst.symlink_to(shared_res, target_is_directory=True)


def prepare_upstream(source, *, include_res=True):
    """Export the pinned game and import the pinned 3DS port into an empty tree beneath build/."""
    source = Path(source).resolve()
    if source.is_symlink() or not source.is_relative_to((ROOT / 'build').resolve()):
        raise ValueError('Generated sources must live beneath build/')
    if source.exists() and any(source.iterdir()):
        raise ValueError('Source destination must be empty; existing work left untouched')
    lock = json.loads((ROOT / 'upstream.lock').read_text())
    reference = resolve_upstream_dir('ezequiel')
    spec = lock['sources']['ezequiel']
    components = [None, *spec['components']]
    # Preflight every imported component before writing a generated source tree.
    for component in components:
        execute(ROOT, reference, 'check', component)
    source.mkdir(parents=True, exist_ok=True)
    game = lock['sources']['pokebw2']
    with tempfile.TemporaryFile() as archive:
        subprocess.run(['git', '-C', str(resolve_upstream_dir('pokebw2')),
                        'archive', game['commit'], *CODE_SOURCE_PATHS], stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive, mode='r:') as tree:
            tree.extractall(source, filter='data')
    if include_res:
        _link_shared_res(source, game['commit'])
    for component in components:
        selected = spec if component is None else spec['components'][component]
        manifest = json.loads((ROOT / selected['manifest']).read_text())
        for entry in manifest['files']:
            destination = source / entry['source']
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / entry['destination'], destination)
    resident = lock['sources']['platinum']
    for entry in json.loads((ROOT / resident['manifest']).read_text())['files']:
        place = resident_place(entry['destination'])
        if place is not None:
            (source / place).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / entry['destination'], source / place)
    return lock


def prepare(source, compat=None, *, include_res=True, local_3d_bgs=False):
    source = Path(source).resolve()
    compat_spec = load_compat_manifest(compat) if compat else None
    lock = prepare_upstream(source, include_res=include_res)
    for patch in PATCHES:
        apply_patch(source, ROOT / patch)
    for original, destination in PROJECT_FILES.items():
        target = source / destination
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / original, target)
    if compat_spec is not None:
        local_3d_src = resolve_local_3d_bgs(compat, local_3d_bgs=local_3d_bgs)
        for patch in compat_spec['patches']:
            apply_patch(source, ROOT / patch)
        for original, destination in compat_spec['files'].items():
            src_path = (
                local_3d_src
                if (local_3d_src is not None and destination == 'port/game/src/bb2_battle_ext.c')
                else (ROOT / original)
            )
            target = source / destination
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, target)
        for patch in compat_spec.get('post_patches', ()):
            apply_patch(source, ROOT / patch)
    return lock


def _overlay_file_map(compat_spec: dict | None, *, local_3d_bgs: bool = False) -> dict[Path, str]:
    mapping: dict[Path, str] = {ROOT / k: v for k, v in PROJECT_FILES.items()}
    if compat_spec is not None:
        local_3d_src = resolve_local_3d_bgs(compat_spec.get('id'), local_3d_bgs=local_3d_bgs)
        for orig, dest in compat_spec['files'].items():
            src_path = (
                local_3d_src
                if (local_3d_src is not None and dest == 'port/game/src/bb2_battle_ext.c')
                else (ROOT / orig)
            )
            mapping[src_path] = dest
    return mapping


def _compute_prepare_fingerprints(
    compat_spec: dict | None,
    *,
    local_3d_bgs: bool = False,
) -> tuple[str, str, dict[str, str]]:
    """Return `(base_fp, files_fp, per_dest_hashes)` for incremental workspace sync."""
    base_h = hashlib.sha256()
    base_h.update(sha256_file(Path(__file__)).encode())
    base_h.update(sha256_file(Path(__file__).with_name('import_ezequiel.py')).encode())
    sources = json.loads((ROOT / 'upstream.lock').read_text())['sources']
    for spec in (sources['ezequiel'], *sources['ezequiel']['components'].values(), sources['platinum']):
        manifest = ROOT / spec['manifest']
        base_h.update(sha256_file(manifest).encode())
        for entry in json.loads(manifest.read_text())['files']:
            path = ROOT / entry['destination']
            if path.resolve() != path:
                raise ValueError(f'Unsafe imported file: {path}')
            base_h.update(sha256_file(path).encode())
            base_h.update(bytes([bool(path.stat().st_mode & 0o111)]))
    base_h.update(b'lock:')
    base_h.update(sha256_file(ROOT / 'upstream.lock').encode())
    for p in PATCHES:
        base_h.update(p.encode())
        base_h.update(sha256_file(ROOT / p).encode())
    if compat_spec is not None:
        for mp in compat_spec.get('manifest_paths', (compat_spec['manifest_path'],)):
            base_h.update(mp.encode())
            base_h.update(sha256_file(ROOT / mp).encode())
        for p in (*compat_spec['patches'], *compat_spec.get('post_patches', ())):
            base_h.update(p.encode())
            base_h.update(sha256_file(ROOT / p).encode())

    files_h = hashlib.sha256()
    per_dest: dict[str, str] = {}
    for src_path, dest in sorted(_overlay_file_map(compat_spec, local_3d_bgs=local_3d_bgs).items(), key=lambda kv: kv[1]):
        digest = sha256_file(src_path)
        per_dest[dest] = digest
        files_h.update(dest.encode())
        files_h.update(digest.encode())

    # Restaging is required if an overlay is itself input to a post-patch.
    if compat_spec and compat_spec.get('post_patches'):
        for patch in compat_spec['post_patches']:
            for line in (ROOT / patch).read_text(encoding='utf-8').splitlines():
                if line.startswith('--- a/'):
                    dest = line[6:].split('\t')[0]
                    if dest in per_dest:
                        base_h.update(per_dest[dest].encode())
    return base_h.hexdigest(), files_h.hexdigest(), per_dest


def _copy_if_changed(src: Path, dst: Path) -> bool:
    """Write `src` -> `dst` only if bytes differ, preserving `dst` mtime when identical."""
    data = src.read_bytes()
    if dst.is_file():
        try:
            if dst.read_bytes() == data:
                return False
        except OSError:
            pass
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(data)
    try:
        os.chmod(dst, src.stat().st_mode & 0o777)
    except OSError:
        pass
    return True


def _prepared_files(tree: Path):
    for top in (*CODE_SOURCE_PATHS, 'port'):
        for path in (tree / top).rglob('*'):
            rel = path.relative_to(tree)
            if path.is_file() and rel.parts[:2] != ('port', 'build'):
                yield str(rel)


def _cache_sources(tree: Path, archive: Path, tracked: list[str]) -> None:
    # Publish before Make runs. No objects, generated build headers or res/ links.
    with tempfile.TemporaryDirectory(dir=archive.parent, prefix='.prepare-') as tmp:
        output = Path(tmp) / archive.name
        with zipfile.ZipFile(output, 'w') as bundle:
            bundle.comment = archive.name.encode()
            for name in tracked:
                bundle.write(tree / name, name)
        output.replace(archive)
    prune_lru(archive.parent, max_entries=4, pattern='*.zip')


def _restore_sources(archive: Path, workspace: Path) -> tuple[list[str], int] | None:
    try:
        bundle = zipfile.ZipFile(archive)
    except (FileNotFoundError, zipfile.BadZipFile):
        return None
    with bundle:
        tracked = bundle.namelist()
        if (bundle.comment != archive.name.encode() or 'port/game/Makefile' not in tracked
                or bundle.testzip() is not None):
            return None
        changed = 0
        for entry in bundle.infolist():
            rel = Path(entry.filename)
            if (not rel.parts or rel.parts[0] not in (*CODE_SOURCE_PATHS, 'port') or
                    '..' in rel.parts or rel.parts[:2] == ('port', 'build')):
                raise ValueError(f'Unsafe prepared source: {rel}')
            target = workspace / rel
            if target.resolve() != target:
                raise ValueError(f'Unsafe prepared destination: {target}')
            data = bundle.read(entry)
            if target.is_file() and target.read_bytes() == data:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            mode = (entry.external_attr >> 16) & 0o777
            if target.stat().st_mode & 0o777 != mode:
                target.chmod(mode)
            changed += 1
        return tracked, changed


def sync_prepared_tree(
    workspace: Path,
    compat: str | None = None,
    *,
    clean: bool = False,
    local_3d_bgs: bool = False,
) -> dict:
    """Prepare or incrementally sync a persistent build workspace under `build/`.

    Preserves `workspace/port/build/` (`.o`, `.d`, `.a`, generated headers) and
    untouched source file mtimes so GNU Make only recompiles modified `.c` files.
    """
    workspace = Path(workspace).absolute()
    if workspace.resolve() != workspace or (ROOT / 'build') not in workspace.parents:
        raise ValueError('Persistent build workspace must live beneath build/')

    compat_spec = load_compat_manifest(compat) if compat else None
    base_fp, files_fp, per_dest = _compute_prepare_fingerprints(compat_spec, local_3d_bgs=local_3d_bgs)
    state_path = workspace / '.prepared-state.json'

    if clean and workspace.exists():
        shutil.rmtree(workspace)

    prev_state: dict | None = None
    if state_path.is_file() and (workspace / 'port' / 'game' / 'Makefile').is_file():
        try:
            prev_state = json.loads(state_path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            prev_state = None

    # Exact match needs no workspace writes.
    if (
        prev_state is not None
        and prev_state.get('compat') == compat
        and prev_state.get('base_fp') == base_fp
        and prev_state.get('files_fp') == files_fp
    ):
        return {'mode': 'up-to-date', 'changed_files': 0}

    # Fast path 1: only overlay C/H files (PROJECT_FILES or compat/src/*) changed!
    if (
        prev_state is not None
        and prev_state.get('compat') == compat
        and prev_state.get('base_fp') == base_fp
    ):
        changed = 0
        overlay_map = _overlay_file_map(compat_spec, local_3d_bgs=local_3d_bgs)
        prev_overlay = prev_state.get('overlay_files', {})
        # Remove deleted overlay files
        for old_dest in set(prev_overlay) - set(per_dest):
            old_path = workspace / old_dest
            if old_path.is_file():
                old_path.unlink()
                changed += 1
        # Copy only changed overlay files (preserving mtimes of untouched ones)
        for src_path, dest in overlay_map.items():
            if prev_overlay.get(dest) != per_dest[dest] or not (workspace / dest).is_file():
                if _copy_if_changed(src_path, workspace / dest):
                    changed += 1
        prev_state['files_fp'] = files_fp
        prev_state['overlay_files'] = per_dest
        state_path.write_text(json.dumps(prev_state, indent=2) + '\n', encoding='utf-8')
        return {'mode': 'overlay-incremental', 'changed_files': changed}

    if prev_state is None and workspace.exists():
        shutil.rmtree(workspace)
    pokebw2_commit = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
    archive = None
    restored = None
    if not local_3d_bgs and not clean:
        archive = global_store_dir('prepared-sources') / f'{base_fp}-{files_fp}.zip'
        restored = _restore_sources(archive, workspace)
    if restored is not None:
        tracked, changed = restored
        mode = 'cached-sources'
    elif prev_state is None:
        prepare(workspace, compat=compat, include_res=False, local_3d_bgs=local_3d_bgs)
        tracked = sorted(_prepared_files(workspace))
        if archive is not None:
            _cache_sources(workspace, archive, tracked)
        changed = len(tracked)
        mode = 'fresh'
    else:
        with tempfile.TemporaryDirectory(prefix='.stage-sync-', dir=workspace.parent) as tmp:
            stage = Path(tmp)
            prepare(stage, compat=compat, include_res=False, local_3d_bgs=local_3d_bgs)
            tracked = sorted(_prepared_files(stage))
            if archive is not None:
                _cache_sources(stage, archive, tracked)
            changed = sum(_copy_if_changed(stage / name, workspace / name) for name in tracked)
        mode = 'patch-incremental'

    if prev_state is not None:
        for removed in set(prev_state['tracked_files']) - set(tracked):
            path = workspace / removed
            if path.is_file():
                path.unlink()
                changed += 1
    _link_shared_res(workspace, pokebw2_commit)
    state = {
        'schema': 1,
        'compat': compat,
        'pokebw2_commit': pokebw2_commit,
        'base_fp': base_fp,
        'files_fp': files_fp,
        'overlay_files': per_dest,
        'tracked_files': tracked,
    }
    with tempfile.NamedTemporaryFile(dir=workspace, delete=False, mode='w') as tmp_state:
        json.dump(state, tmp_state, indent=2)
    os.replace(tmp_state.name, state_path)
    return {'mode': mode, 'changed_files': changed}
