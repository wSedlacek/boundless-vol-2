#include "capture_contract.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    unsigned char cpu[FG_VRAM_OWNER_PAGES * FG_VRAM_OWNER_PAGE_SIZE];
    unsigned char gpu[FG_VRAM_OWNER_PAGES * FG_VRAM_OWNER_PAGE_SIZE];
    unsigned uploads;
    unsigned downloads;
    FgVramOwner *owner;
} Store;

static int upload(void *context, unsigned page, uint64_t version)
{
    Store *store = context;
    (void)version;
    memcpy(store->gpu + page * FG_VRAM_OWNER_PAGE_SIZE, store->cpu + page * FG_VRAM_OWNER_PAGE_SIZE,
           FG_VRAM_OWNER_PAGE_SIZE);
    store->uploads++;
    return 1;
}

static int download(void *context, unsigned page, uint64_t version)
{
    Store *store = context;
    (void)version;
    memcpy(store->cpu + page * FG_VRAM_OWNER_PAGE_SIZE, store->gpu + page * FG_VRAM_OWNER_PAGE_SIZE,
           FG_VRAM_OWNER_PAGE_SIZE);
    store->downloads++;
    return 1;
}

int main(void)
{
    NitroCaptureContract contract;
    NitroCaptureJob a, b;
    Store store;
    /* Bank C, block 0, 256x192, enable, mode blend-ish — title/door-sized dest. */
    const uint32_t cap_c = 0x80000000u | (2u << 16) | (3u << 20);
    size_t dest = nitro_capture_dest_offset(cap_c);
    size_t bytes = nitro_capture_dest_bytes(cap_c);

    assert(dest == 2u * NITRO_CAPTURE_BANK_BYTES);
    assert(bytes == 256u * 192u * 2u);
    assert(nitro_capture_dest_offset(0x80000000u | (1u << 18) | (3u << 16)) ==
           3u * NITRO_CAPTURE_BANK_BYTES + 0x8000u);

    memset(&store, 0, sizeof(store));
    nitro_capture_contract_init(&contract, upload, download, &store);
    store.owner = &contract.owner;
    assert(contract.ready);
    assert(fg_vram_owner_read(&contract.owner, 0, 16384, 0));

    /* Epoch submit/complete/wait stubs still hold. */
    nitro_capture_contract_begin_epoch(&contract, 1);
    assert(nitro_capture_contract_submit(&contract, &a));
    assert(a.mandatory && a.epoch == 1 && !a.done && contract.pending == 1);
    assert(nitro_capture_contract_complete(&contract, &a));
    assert(a.done && contract.completed == 1 && contract.pending == 0);

    nitro_capture_contract_begin_epoch(&contract, 2);
    assert(nitro_capture_contract_submit(&contract, &b));
    assert(nitro_capture_contract_wait(&contract, &b));
    assert(b.done && contract.waited == 1);
    assert(contract.submitted == 2);

    {
        NitroCaptureJob future = {.epoch = 99, .mandatory = 1, .done = 0};
        assert(!nitro_capture_contract_complete(&contract, &future));
    }

    /* Capture publish → GPU ownership; CPU observe downloads before readers. */
    {
        NitroCaptureJob job;
        unsigned downloads_before;

        nitro_capture_contract_begin_epoch(&contract, 3);
        assert(nitro_capture_contract_submit(&contract, &job));
        assert(!nitro_capture_contract_cpu_observe(&contract, &job, cap_c)); /* not published */
        assert(nitro_capture_contract_publish(&contract, &job, cap_c));
        assert(job.published && job.done && contract.published == 1);
        assert(contract.owner.gpuDirty != 0);
        downloads_before = store.downloads;
        assert(nitro_capture_contract_cpu_observe(&contract, &job, cap_c));
        assert(store.downloads > downloads_before);
    }

    /* Game write wins: CPU reclaim clears GPU dirty for touched pages. */
    {
        NitroCaptureJob job;
        uint64_t dirty_after_publish;

        nitro_capture_contract_begin_epoch(&contract, 4);
        assert(nitro_capture_contract_submit(&contract, &job));
        assert(nitro_capture_contract_publish(&contract, &job, cap_c));
        dirty_after_publish = contract.owner.gpuDirty;
        assert(dirty_after_publish != 0);
        assert(nitro_capture_contract_game_write(&contract, dest, FG_VRAM_OWNER_PAGE_SIZE));
        assert((contract.owner.gpuDirty & (UINT64_C(1) << (dest / FG_VRAM_OWNER_PAGE_SIZE))) == 0);
    }

    /* Shared install used by resident ComposeInit / CaptureService. */
    {
        NitroCaptureContract *shared = nitro_capture_contract_install(upload, download, &store);
        NitroCaptureJob job;

        assert(shared == nitro_capture_contract_shared());
        nitro_capture_contract_begin_epoch(shared, 10);
        assert(nitro_capture_contract_submit(shared, &job));
        assert(nitro_capture_contract_publish(shared, &job, cap_c));
        assert(nitro_capture_contract_cpu_observe(shared, &job, 0));
    }

    /* Disabled DISPCAPCNT refuses publish. */
    {
        NitroCaptureJob job;
        nitro_capture_contract_begin_epoch(&contract, 5);
        assert(nitro_capture_contract_submit(&contract, &job));
        assert(!nitro_capture_contract_publish(&contract, &job, cap_c & ~0x80000000u));
        assert(!job.published);
        assert(nitro_capture_contract_complete(&contract, &job));
    }

    /* Barrier refuses unfinished captures; succeeds after publish clears pending. */
    {
        NitroCaptureJob job;
        unsigned barriers_before = contract.barriers;

        nitro_capture_contract_begin_epoch(&contract, 6);
        assert(nitro_capture_contract_submit(&contract, &job));
        assert(!nitro_capture_contract_barrier(&contract));
        assert(nitro_capture_contract_publish(&contract, &job, cap_c));
        assert(nitro_capture_contract_barrier(&contract));
        assert(contract.barriers == barriers_before + 1);
    }

    puts("Capture contract: epoch submit/complete/wait and ownership init stubs pass");
    puts("Capture contract: publish marks dest GPU-owned; CPU observe downloads; game write reclaims");
    puts("Capture contract: barrier refuses pending jobs then syncs after publish");
    return 0;
}
