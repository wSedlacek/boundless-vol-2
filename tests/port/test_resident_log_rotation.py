"""Exercise the unified OpenTelemetry file rotation on a temporary filesystem."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class ResidentLogRotationTests(unittest.TestCase):
    def test_retains_twelve_launches_and_previous_name(self):
        root = Path(__file__).resolve().parents[2]
        inc = root / '3ds_port/nitro/include'
        proto = root / '3ds_port/nitro/src/platform/otel_proto.c'
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            driver = folder / 'rotate.c'
            driver.write_text('''#include <nitro_port_otel.h>
int main(void) { NitroOtel_RotateFiles("."); return 0; }
''')
            exe = folder / 'rotate'
            subprocess.run(
                ['cc', '-std=c99', '-O2', '-Wall', '-Werror', f'-I{inc}', str(proto), str(driver), '-o', str(exe)],
                check=True,
            )
            for launch in range(20):
                subprocess.run([str(exe)], cwd=folder, check=True)
                (folder / 'telemetry.otel.jsonl').write_text(str(launch))
            names = ['telemetry.otel.jsonl', 'telemetry_prev.otel.jsonl'] + [
                f'telemetry_prev_{i:02}.otel.jsonl' for i in range(2, 12)
            ]
            self.assertEqual(sorted(folder.glob('telemetry*.otel.jsonl')), sorted(folder / n for n in names))
            self.assertEqual([int((folder / n).read_text()) for n in names], list(range(19, 7, -1)))
