"""Exercise the ARM9 actor filters with host replacements for engine calls."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


class ActorSaveTests(unittest.TestCase):
    def test_transient_models_are_filtered_in_both_directions(self):
        source = (ROOT / 'nds/payload/overworld_qol.c').read_text()
        hooks = source[source.index('void c_hook_actor_save_save'):source.index('// --- 3.')]
        for address, mock in {
            '((fn_actor_init)0x0200FB5Du)': 'clear_entries',
            '((fn_actor_iter_save)0x0200FDD9u)': 'next_actor',
            '((fn_actor_save_one)0x0200FBE5u)': 'save_one',
            '((fn_actor_iter_load)0x0200FE11u)': 'allocate_actor',
            '((fn_actor_load_one)0x0200FC85u)': 'load_one',
        }.items():
            hooks = hooks.replace(address, mock)
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'actors'
            subprocess.run(['cc', '-std=c11', '-x', 'c', '-', '-o', exe],
                           input=MOCKS + hooks + CHECK, text=True, check=True)
            subprocess.run([exe], check=True)


MOCKS = r"""
#include <stdint.h>
#include <assert.h>
#include <string.h>
typedef struct { uint32_t flags, movement; uint16_t uid, zone, model; } Actor;
typedef struct { uint32_t flags, pad[3]; uint16_t zone, model; uint8_t rest[60]; } Entry;
static Actor actors[] = {{1,0,0,437,0xe8a8}, {1,0,1,437,11}, {1,0x100000,2,437,12}};
static Entry entries[64];
static unsigned allocated;
static void clear_entries(void *p) { memset(p, 0, sizeof entries); }
static unsigned next_actor(void *s, void **a, uint32_t *i) {
    if (*i == 3) return 0;
    *a = &actors[(*i)++];
    return 1;
}
static void save_one(Actor *a, void *p) {
    Entry *e = p;
    e->flags = a->flags; e->zone = a->zone; e->model = a->model;
}
static void *allocate_actor(void *s) { ++allocated; return actors; }
static void load_one(void *a, void *p, void *s) { assert(((Entry *)p)->model == 11); }
"""

CHECK = r"""
int main(void) {
    uint16_t system[4] = {0};
    c_hook_actor_save_save(system, entries);
    assert(entries[0].model == 11 && !entries[1].flags);
    // An old save can contain a transient actor before a real NPC.
    entries[63] = entries[0];
    entries[0].model = 0xe8a8;
    c_hook_actor_save_load(system, entries);
    assert(allocated == 1 && system[3] == 64);
}
"""
