import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class BuildPolicyTests(unittest.TestCase):
    def test_environment_switches_are_available_only_in_debug_builds(self):
        fixture = '''#include <assert.h>
#include <string.h>
#include "nitro_port_build_policy.h"
int main(void) {
    const char *value = PORT_DEBUG_ENV("POKEBW_POLICY_FIXTURE");
#if PORT_DEBUG
    assert(value != NULL && strcmp(value, "enabled") == 0);
#else
    assert(value == NULL);
#endif
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'policy.c'
            source.write_text(fixture)
            for debug in (0, 1):
                binary = Path(temporary) / f'policy-{debug}'
                subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                                f'-DPORT_DEBUG={debug}', '-I' + str(ROOT / '3ds_port/nitro/include'),
                                str(source), '-o', str(binary)], check=True)
                subprocess.run([str(binary)], env=dict(os.environ, POKEBW_POLICY_FIXTURE='enabled'), check=True)
