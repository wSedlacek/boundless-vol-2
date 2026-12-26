"""Replay a gate load burst and sustained display misses at 4x."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class GateSpeedTests(unittest.TestCase):
    def test_entry_burst_and_sustained_overload(self):
        root = Path(__file__).resolve().parents[2]
        patch = next((root / 'patches/port').glob('0002-*'))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            args = ['git', 'apply']
            for rel in ('port/nitro/src/port_speed.c', 'port/nitro/include/nitro_port_speed.h'):
                path = folder / rel
                path.parent.mkdir(parents=True)
                path.write_bytes((root / '3ds_port/game/resident/nitro' / path.name).read_bytes())
                args.append('--include=' + rel)
            subprocess.run([*args, str(patch)], cwd=folder, check=True)
            driver = folder / 'speed.c'
            driver.write_text(r"""
#include <assert.h>
#include <nitro_port_speed.h>
static void shown(int late) {
    while (!NitroPort_SpeedHalt(8)) {}
    NitroPort_SpeedNote(late, late ? 46100 : 7000);
}
int main(void) {
    NitroPort_SpeedReset();
    /* Recover as soon as a late spike ages out, between fixed windows. */
    for(int i=0;i<9;i++) shown(1);
    assert(NitroPort_SpeedComposeEvery()==3);
    for(int i=0;i<17;i++) shown(0);
    shown(1);
    for(int i=0;i<31;i++) shown(0);
    assert(NitroPort_SpeedComposeEvery()==3);
    shown(0);
    assert(NitroPort_SpeedComposeEvery()==2);
    NitroPort_SpeedReset();
    /* A miss followed four shown halts later by another during loading. */
    for(int i=0;i<100;i++) {
        shown(i==0 || i==4);
        assert(NitroPort_SpeedComposeEvery()==2);
    }
    for(int i=0;i<8;i++) {
        shown(1);
        assert(NitroPort_SpeedComposeEvery()==2);
    }
    shown(1);
    assert(NitroPort_SpeedComposeEvery()==3);
    /* Retry after the first clean half-second. A failed trial backs off. */
    for(int i=0;i<32;i++) shown(0);
    assert(NitroPort_SpeedComposeEvery()==2);
    for(int i=0;i<9;i++) shown(1);
    assert(NitroPort_SpeedComposeEvery()==3);
    for(int i=0;i<32;i++) shown(0);
    assert(NitroPort_SpeedComposeEvery()==3);
    for(int i=0;i<32;i++) shown(0);
    assert(NitroPort_SpeedComposeEvery()==2);
    shown(1);
    for(int i=0;i<30;i++) shown(0);
    shown(1);
    assert(NitroPort_SpeedComposeEvery()==3);
    NitroPort_SpeedHalt(2);
    assert(NitroPort_SpeedComposeEvery()==1);
    for(int i=0;i<=32;i++) shown(i==0 || i==32);
    assert(NitroPort_SpeedComposeEvery()==2);
}
""")
            exe = folder / 'test'
            subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-Iport/nitro/include',
                            'port/nitro/src/port_speed.c', str(driver), '-o', str(exe)],
                           cwd=folder, check=True)
            subprocess.run([str(exe)], check=True)
