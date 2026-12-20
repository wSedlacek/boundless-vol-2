from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import apply_patch


class ResidentHeapBudgetTests(unittest.TestCase):
    def test_resident_overrides_unlimited_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            target = temporary / 'port/game/resident/main_3ds.c'
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / '3ds_port/game/resident/main_3ds.c').read_bytes())
            apply_patch(temporary, ROOT / 'patches/port/0008-resident-3ds-runtime-and-threading.patch')
            function = re.search(r'^uint64_t NitroPort_HeapFree\(void\)\n\{.*?^\}',
                                 target.read_text(), re.M | re.S)
            self.assertIsNotNone(function)
            (temporary / 'resident.c').write_text('''
#include <stdint.h>
struct mallinfo { int uordblks; };
extern uint32_t __ctru_heap_size;
extern struct mallinfo mallinfo(void);
''' + function[0])
            (temporary / 'fallback.c').write_text('''
#include <stdint.h>
__attribute__((weak)) uint64_t NitroPort_HeapFree(void) { return ~0ull; }
''')
            (temporary / 'main.c').write_text('''
#include <assert.h>
#include <stdint.h>
struct mallinfo { int uordblks; };
uint32_t __ctru_heap_size = 54u << 20;
static int used;
struct mallinfo mallinfo(void) { return (struct mallinfo){used}; }
extern uint64_t NitroPort_HeapFree(void);
int main(void) {
    assert(NitroPort_HeapFree() == (54u << 20));
    used = 40u << 20;
    assert(NitroPort_HeapFree() == (14u << 20));
    used = 54u << 20;
    assert(NitroPort_HeapFree() == 0);
    used++;
    assert(NitroPort_HeapFree() == 0);
    used = -1;
    assert(NitroPort_HeapFree() == 0);
    return 0;
}
''')
            binary = temporary / 'test'
            subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                            str(temporary / 'resident.c'), str(temporary / 'fallback.c'),
                            str(temporary / 'main.c'), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
