import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import apply_patch
from tools.workspace import resolve_upstream_dir


def function(source, name):
    # These three bodies contain no brace-bearing literals; retain their real C/preprocessor contents.
    match = re.search(r'^BOOL ' + re.escape(name) + r'\([^\n]+\) \{', source, re.M)
    if match is None:
        raise ValueError('Missing function: ' + name)
    depth = 1
    position = match.end()
    while depth:
        if source[position] == '{':
            depth += 1
        elif source[position] == '}':
            depth -= 1
        position += 1
    return source[match.start():position]


class NativeAIBehaviorTests(unittest.TestCase):
    def test_rebased_vm_operands_use_post_read_pc(self):
        pin = json.loads((ROOT / 'upstream.lock').read_text())['sources']['pokebw2']['commit']
        patch = ROOT / 'patches/pokebw2/0007-wide-battle-hud-and-messages.patch'
        paths = re.findall(r'^--- a/(.*)$', patch.read_text(), re.M)
        output = ROOT / 'build/tests'
        output.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output, prefix='native-ai-') as temporary:
            source = Path(temporary)
            for path in paths:
                target = source / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(subprocess.check_output(
                    ['git', '-C', str(resolve_upstream_dir('pokebw2')), 'show', f'{pin}:{path}']))
            apply_patch(source, patch)
            ai = (source / 'src/battle/ai/ai_trainer_ai.c').read_text()
            bodies = '\n\n'.join(function(ai, name) for name in
                                  ('AIIfResultInList', 'AIIfResultNotInList', 'AIJumpByMoveEffect'))
            (source / 'ai_functions.inc').write_text(bodies)
            binary = source / 'test_native_ai'
            subprocess.run(['cc', '-std=c99', '-O2', '-fwrapv', '-Wall', '-Wextra', '-Werror',
                            '-DSDK_PORT_3DS', '-I' + str(source),
                            str(ROOT / 'tests/port/native_ai_fixture.c'), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True)
