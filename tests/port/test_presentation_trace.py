from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools' / 'port')]
from prepare_project import PATCHES, apply_patch


class PresentationTraceTests(unittest.TestCase):
    def test_concurrent_records_are_unique_and_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = 'port/game/resident/port_compose_pica.c'
            target = root / relative
            target.parent.mkdir(parents=True)
            target.write_bytes((ROOT / '3ds_port/game/resident/port_compose_pica.c').read_bytes())
            for name in PATCHES:
                patch = ROOT / name
                if f'--- a/{relative}\n' in patch.read_text():
                    apply_patch(root, patch, include=relative)
            text = target.read_text()
            start = text.index('#define CAP_TRACE_MAX')
            code = text[start:text.index('static u32 capture_trace_hash', start)]
            fixture = r'''
#include <assert.h>
#include <stdint.h>
#include <pthread.h>
typedef uint32_t u32;
typedef uint64_t u64;
static u32 sVBlanks = 7;
static u64 tick;
static u64 svcGetSystemTick(void) { return __atomic_fetch_add(&tick, 1, __ATOMIC_RELAXED); }
'''
            fixture += code
            fixture += r'''
static void *produce(void *arg) {
    unsigned base = (unsigned)(uintptr_t)arg * 2000;
    for (unsigned n = 0; n < 2000; ++n)
        capture_trace(1, 1, 123, base + n, 456, 789, 16, base + n + 1);
    return NULL;
}
int main(void) {
    pthread_t threads[4];
    unsigned char seen[8000] = {0};
    capture_trace(1, 1, 0, 0, 0, 0, 0, 0);
    assert(sCapTraceNext == 0);
    __atomic_store_n(&sCapTraceOn, 1u, __ATOMIC_RELEASE);
    for (unsigned n = 0; n < 4; ++n) assert(!pthread_create(&threads[n], NULL, produce, (void *)(uintptr_t)n));
    for (unsigned n = 0; n < 4; ++n) assert(!pthread_join(threads[n], NULL));
    __atomic_store_n(&sCapTraceOn, 0u, __ATOMIC_RELEASE);
    assert(sCapTraceNext == 8000);
    for (unsigned n = 0; n < CAP_TRACE_MAX; ++n) {
        const struct CapTrace *r = &sCapTrace[n];
        assert(__atomic_load_n(&r->ready, __ATOMIC_ACQUIRE));
        assert(r->seq < 8000 && !seen[r->seq]);
        seen[r->seq] = 1;
        assert(r->now == 7 && r->stamp == 123 && r->target == 456 && r->serial == 789);
        assert(r->kind == 1 && r->screen == 1 && r->bright == 16 && r->hash == r->seq + 1);
    }
    capture_trace(1, 1, 0, 0, 0, 0, 0, 0);
    assert(sCapTraceNext == 8000);
    {
        unsigned char io[0x100] = {0}, oam[0x400] = {0}, palette[0x400] = {0};
        // Memory evidence is gated with the capture and uses the immutable caller buffers.
        sCapTraceNext = 0;
        NitroPort_ComposeTraceMemory(7, 1, 55, io, oam, palette);
        assert(sCapTraceNext == 0);
        __atomic_store_n(&sCapTraceOn, 1u, __ATOMIC_RELEASE);
        NitroPort_ComposeTraceMemory(7, 1, 55, io, oam, palette);
        assert(sCapTraceNext == 1 && sCapTrace[0].stamp == 55 && sCapTrace[0].kind == 7);
        assert(sCapTrace[0].seq == 0x1f116dc5u); // FNV-1a of 1024 zero bytes.
        assert(sCapTrace[0].serial == 0x1f116dc5u);
        oam[0] = 1;
        NitroPort_ComposeTraceMemory(7, 1, 56, io, oam, palette);
        assert(sCapTraceNext == 2 && sCapTrace[0].seq != sCapTrace[1].seq);
        assert(sCapTrace[0].serial == sCapTrace[1].serial);
        __atomic_store_n(&sCapTraceOn, 0u, __ATOMIC_RELEASE);
    }
    return 0;
}
'''
            source = root / 'test.c'
            source.write_text(fixture)
            binary = root / 'test'
            subprocess.run(['cc', '-std=c99', '-O2', '-Wall', '-Wextra', '-Werror', '-pthread',
                            str(source), '-o', str(binary)], check=True)
            subprocess.run([str(binary)], check=True, timeout=5)
