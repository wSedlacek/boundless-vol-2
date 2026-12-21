/* Exercise the production reader and account for all of its heap payloads. */
#include <assert.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static size_t live, capacity = 64u << 20;
typedef union { size_t size; max_align_t alignment; } Allocation;
static void *tracked_malloc(size_t size)
{
    Allocation *p = malloc(sizeof(*p) + size);
    if (!p) return NULL;
    p->size = size;
    live += size;
    return p + 1;
}
static void tracked_free(void *pointer)
{
    if (pointer) {
        Allocation *p = (Allocation *)pointer - 1;
        live -= p->size;
        free(p);
    }
}
static void *tracked_calloc(size_t count, size_t size)
{
    void *p = tracked_malloc(count * size);
    if (p) memset(p, 0, count * size);
    return p;
}
#define malloc tracked_malloc
#define calloc tracked_calloc
#define free tracked_free
#include "pak.c"
#undef malloc
#undef calloc
#undef free

static uint64_t heap_free(void) { return live < capacity ? capacity - live : 0; }
static unsigned char output[128 * 1024];
static void read_check(Pak *pak, uint32_t offset, size_t size)
{
    size_t i;
    assert(pak_read(pak, 7, offset, output, size) == PAK_OK);
    for (i = 0; i < size; i++) {
        size_t at = offset + i;
        assert(output[i] == (unsigned char)(at * 137u + at / 8192u * 17u));
    }
}
static unsigned allocated(const Pak *pak)
{
    unsigned i, count = 0;
    for (i = 0; i < PAK_BLOCKS_MAX; i++) count += pak->blocks[i].data != NULL;
    return count;
}
int main(int argc, char **argv)
{
    const size_t reserve = 8u << 20;
    Pak *pak = NULL;
    size_t base, before;
    unsigned first;
    uint32_t reads, after;
    uint32_t size, aligned;
    uint64_t absolute;
    assert(argc == 2);
    assert(pak_open(argv[1], "budget-test", &pak) == PAK_OK);
    base = live;
    assert(pak_locate(pak, 7, &absolute, &size) == PAK_OK);
    aligned = 768 * 1024 - (uint32_t)absolute;
    pak_set_cache_budget(pak, heap_free, reserve);
    /* No cache memory, including scratch: exact reads still succeed. */
    capacity = 0;
    read_check(pak, 13, sizeof(output));
    assert(live == base && allocated(pak) == 0);
    capacity = base + reserve + 64 * 1024;
    read_check(pak, 256 * 1024, sizeof(output));
    assert(live <= capacity - reserve);
    first = allocated(pak);
    assert(first > 0 && first <= 8 && pak->slots == PAK_BLOCKS);
    /* No growth allowed: LRU storage is reused, without shrinking the limit. */
    capacity = live + reserve;
    before = live;
    read_check(pak, aligned, 8192);
    assert(live <= before && allocated(pak) == first && pak->slots == PAK_BLOCKS);
    pak_stats(pak, &reads, NULL);
    read_check(pak, aligned, 8192);
    pak_stats(pak, &after, NULL);
    assert(after == reads);
    /* Sub-8 KB unaligned reads (like SDAT wave chunks) must still populate LRU
     * slots directly when scratch is unavailable under tight budget. */
    read_check(pak, aligned + 8192 + 123, 4600);
    assert(live <= before && allocated(pak) == first);
    pak_stats(pak, &reads, NULL);
    read_check(pak, aligned + 8192 + 123, 4600);
    pak_stats(pak, &after, NULL);
    assert(after == reads);
    /* Freed gameplay memory can be used later: pressure is not permanent. */
    capacity = live + reserve + 512 * 1024;
    read_check(pak, 1024 * 1024, sizeof(output));
    assert(allocated(pak) > first && live <= capacity - reserve);
    /* A denied larger scratch request must never destroy an existing scratch buffer. */
    assert(pak->scratch != NULL && pak->scratch_size >= 8192);
    capacity = live + reserve;
    {
        size_t keep_scratch = pak->scratch_size;
        read_check(pak, 512 * 1024, sizeof(output));
        assert(pak->scratch != NULL && pak->scratch_size == keep_scratch);
    }
    /* A foreground read wins one slot while a speculative read is in flight. */
    {
        uint64_t start;
        PakCacheStats stats;
        unsigned char batch[32768];
        uint32_t pos = 1536 * 1024 - (uint32_t)absolute;
        before = live;
        assert(!pak_prefetch_plan(pak, 7, size, sizeof(batch), &start));
        assert(pak_prefetch_plan(pak, 7, pos, sizeof(batch), &start) == sizeof(batch));
        assert(start == absolute + pos);
        assert(fseek(pak->file, (long)start, SEEK_SET) == 0);
        assert(fread(batch, 1, sizeof(batch), pak->file) == sizeof(batch));
        read_check(pak, pos, 8);
        pak_prefetch_publish(pak, start, batch, sizeof(batch));
        pak_prefetch_publish(pak, start, batch, sizeof(batch));
        pak_stats(pak, &reads, NULL);
        read_check(pak, pos, sizeof(batch));
        read_check(pak, pos, sizeof(batch));
        pak_stats(pak, &after, NULL);
        pak_cache_stats(pak, &stats);
        assert(reads == after && stats.prefetched == 3 && stats.used == 3);
        assert(live <= before);
        read_check(pak, pos + sizeof(batch) - 16, 48);
        pak_cache_stats(pak, &stats);
        assert(stats.miss_offset == 16 && stats.miss_bytes == 32);
    }
    pak_close(pak);
    assert(live == 0);
    return 0;
}
