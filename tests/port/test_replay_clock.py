import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ReplayClockTests(unittest.TestCase):
    def test_parser_and_resident_opt_in_clock(self):
        patch = (ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch').read_text()
        patched = '\n'.join(line[1:] for line in patch.splitlines()
                            if line.startswith(('+', ' ')) and not line.startswith('+++'))
        function = re.search(r'^int NitroPort_ReplayClock\(long long \*seconds\)\n\{.*?^\}',
                             patched, re.M | re.S)[0]
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            source = temporary / 'test.c'
            source.write_text('''
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include "replay_clock.h"
static const char sRuntimeDir[] = "profile";
#define NitroPort_Log(...) ((void)0)
static uint32_t sGameFrames;
''' + function + '''
int main(int argc, char **argv) {
    long long seconds = 123, base;
    time_t parsed;
    struct tm value;
    assert(argc == 2);
    assert(!ReplayClock_Parse("2026-02-29-12-00", &parsed));
    assert(!ReplayClock_Parse("2026-04-31-12-00", &parsed));
    assert(!ReplayClock_Parse("2026-12-03-24-00", &parsed));
    assert(!ReplayClock_Parse("2026-12-03-12-60", &parsed));
    assert(!ReplayClock_Parse("2026-12-03-12-00x", &parsed));
    assert(!ReplayClock_Parse("2026/12-03-12-00", &parsed));
    assert(ReplayClock_Parse("2024-02-29-23-59", &parsed));
    parsed += 60;
    value = *localtime(&parsed);
    assert(value.tm_mon == 2 && value.tm_mday == 1 && value.tm_hour == 0 && value.tm_min == 0);
    if (argv[1][0] == '0') {
        assert(!NitroPort_ReplayClock(&seconds));
        assert(seconds == 123);
        return 0;
    }
    assert(NitroPort_ReplayClock(&seconds));
    base = seconds;
    assert(ReplayClock_Parse("2026-12-03-12-00", &parsed));
    assert(base == (long long)parsed);
    sGameFrames = 59;
    assert(NitroPort_ReplayClock(&seconds) && seconds == base);
    sGameFrames = 60;
    assert(NitroPort_ReplayClock(&seconds) && seconds == base + 1);
    sGameFrames = 120;
    assert(NitroPort_ReplayClock(&seconds) && seconds == base + 2);
    return 0;
}
''')
            binary = temporary / 'test'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror',
                            '-I' + str(ROOT / 'tools' / 'port'), str(source), '-o', str(binary)], check=True)
            (temporary / "profile").mkdir()
            clock = temporary / "profile" / "clock.txt"
            for zone in ('UTC', 'America/Los_Angeles'):
                env = dict(os.environ, TZ=zone)
                clock.unlink(missing_ok=True)
                subprocess.run([str(binary), '0'], cwd=temporary, env=env, check=True)
                for text, enabled in (('2026-12-03-12-00\n', '1'),
                                      ('2026-02-29-12-00\n', '0'),
                                      ('2026-12-03-12-00 junk\n', '0')):
                    clock.write_text(text)
                    subprocess.run([str(binary), enabled], cwd=temporary, env=env, check=True)
