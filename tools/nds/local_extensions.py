"""Explicit, private build extensions. No extension is loaded by default."""
from functools import lru_cache
import importlib.util
import os
from pathlib import Path
import subprocess


@lru_cache(maxsize=1)
def load_local_extension():
    value = os.environ.get('BOUNDLESS_LOCAL_EXTENSION')
    if not value:
        return None
    path = Path(value).resolve(strict=True)
    root = Path(__file__).resolve().parents[2]
    if not path.is_relative_to(root / 'patches/local'):
        raise ValueError('Local extensions must live under ignored patches/local/')
    result = subprocess.run(['git', 'ls-files', '--error-unmatch', str(path)], cwd=root,
                            capture_output=True)
    if result.returncode == 0:
        raise ValueError('Refusing to load a tracked local extension')
    spec = importlib.util.spec_from_file_location('boundless_local_extension', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, 'apply', None)):
        raise ValueError('Local extension must define apply(rom)')
    return module


def validate_payload_configuration():
    """Prevent reusing private payload code in a normal build (or the reverse)."""
    marker = Path('build/nds/payload-extension.txt')
    expected = os.environ.get('BOUNDLESS_LOCAL_EXTENSION', '')
    if not marker.is_file() or marker.read_text() != expected:
        raise RuntimeError('Payload extension configuration changed; rebuild make payload with the intended LOCAL_FEATURES_MK')
