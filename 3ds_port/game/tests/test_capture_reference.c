/* CPU-reference capture through ownership barriers (ARCHITECTURE §6.6 / V8).
 * Proves reference blend bytes survive publish → barrier into the CPU window,
 * including title-style same-bank feedback across epochs. */
#include "capture_contract.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    unsigned char cpu[FG_VRAM_OWNER_PAGES * FG_VRAM_OWNER_PAGE_SIZE];
    unsigned char gpu[FG_VRAM_OWNER_PAGES * FG_VRAM_OWNER_PAGE_SIZE];
    unsigned uploads;
    unsigned downloads;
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

static void bank_pages(unsigned char *base, size_t bank_offset, uint8_t *pages[NITRO_CAPTURE_BANK_PAGES])
{
    unsigned i;

    for (i = 0; i < NITRO_CAPTURE_BANK_PAGES; i++) {
        pages[i] = base + bank_offset + (size_t)i * FG_VRAM_OWNER_PAGE_SIZE;
    }
}

static unsigned expected_channel(unsigned a, unsigned b, unsigned fa, unsigned fb, int aa, int ab)
{
    unsigned out = ((aa ? a * fa : 0u) + (ab ? b * fb : 0u) + 8u) / 16u;
    return out > 31u ? 31u : out;
}

int main(void)
{
    NitroCaptureContract contract;
    Store store;
    /* Bank A, block 0, 128x128, enable, A+B blend, source A = 3D. Title-sized. */
    const uint32_t cap = 0x80000000u | (0u << 16) | (0u << 20) | (1u << 24) | (3u << 29);
    const size_t bank = nitro_capture_dest_offset(cap) & ~(NITRO_CAPTURE_BANK_BYTES - 1u);
    uint8_t *gpu_pages[NITRO_CAPTURE_BANK_PAGES];
    const uint8_t *src_pages[NITRO_CAPTURE_BANK_PAGES];
    uint32_t dots[128u * 256u];
    unsigned checks = 0;
    unsigned frame, x, line;

    memset(&store, 0, sizeof(store));
    nitro_capture_contract_init(&contract, upload, download, &store);
    assert(fg_vram_owner_read(&contract.owner, 0, FG_VRAM_OWNER_PAGE_SIZE, 0));

    /* Pending capture blocks the frame-boundary barrier (deadline pressure). */
    {
        NitroCaptureJob pending;

        nitro_capture_contract_begin_epoch(&contract, 1);
        assert(nitro_capture_contract_submit(&contract, &pending));
        assert(contract.pending == 1);
        assert(!nitro_capture_contract_barrier(&contract));
        assert(contract.waited == 1);
        assert(nitro_capture_contract_complete(&contract, &pending));
        assert(nitro_capture_contract_barrier(&contract));
        assert(contract.barriers == 1);
    }

    bank_pages(store.gpu, bank, gpu_pages);
    for (line = 0; line < NITRO_CAPTURE_BANK_PAGES; line++) {
        src_pages[line] = store.cpu + bank + (size_t)line * FG_VRAM_OWNER_PAGE_SIZE;
    }

    /* Reference frame → publish → barrier: CPU window matches GPU golden bytes. */
    {
        NitroCaptureJob job;
        unsigned fa = 12, fb = 4;
        uint32_t dispcapcnt = cap | fa | (fb << 8);
        unsigned halfwords;
        unsigned downloads_before;

        memset(dots, 0, sizeof(dots));
        for (x = 0; x < 128; x++) {
            unsigned a = x & 31u;
            dots[x] = 0xff000000u | (a << 19) | (a << 11) | (a << 3);
        }
        nitro_capture_contract_begin_epoch(&contract, 2);
        assert(nitro_capture_contract_submit(&contract, &job));
        halfwords = nitro_capture_contract_reference_frame(&contract, &job, dispcapcnt, 0, NULL, dots, gpu_pages,
                                                          src_pages);
        assert(halfwords == 128u * 128u);
        assert(job.published && contract.pending == 0);
        assert(contract.owner.gpuDirty != 0);
        downloads_before = store.downloads;
        assert(nitro_capture_contract_barrier(&contract));
        assert(store.downloads > downloads_before);
        assert(contract.owner.gpuDirty == 0);
        for (x = 0; x < 128; x++) {
            uint16_t actual;
            unsigned a = x & 31u;
            unsigned c = expected_channel(a, 0, fa, fb, 1, 0);
            uint16_t want = (uint16_t)(0x8000u | c | (c << 5) | (c << 10));

            memcpy(&actual, store.cpu + bank + x * 2u, 2);
            assert(actual == want);
            checks++;
        }
        /* GPU and CPU banks are byte-identical after the barrier. */
        assert(memcmp(store.cpu + bank, store.gpu + bank, NITRO_CAPTURE_BANK_BYTES) == 0);
    }

    /* Same-bank feedback across epochs: barrier before the next source-B read. */
    {
        uint16_t history[128];

        memset(history, 0, sizeof(history));
        memset(store.cpu + bank, 0, NITRO_CAPTURE_BANK_BYTES);
        memset(store.gpu + bank, 0, NITRO_CAPTURE_BANK_BYTES);
        assert(nitro_capture_contract_game_write(&contract, bank, NITRO_CAPTURE_BANK_BYTES));
        for (frame = 0; frame < 64; frame++) {
            NitroCaptureJob job;
            unsigned fa = frame & 1u ? 8u : 12u, fb = 16u - fa;
            uint32_t dispcapcnt = cap | fa | (fb << 8);
            unsigned halfwords;

            for (x = 0; x < 128; x++) {
                unsigned a = (x + frame) & 31u;
                dots[x] = 0xff000000u | (a << 19) | (a << 11) | (a << 3);
            }
            nitro_capture_contract_begin_epoch(&contract, 10u + frame);
            assert(nitro_capture_contract_submit(&contract, &job));
            /* Source B is the CPU window from the previous barrier (DS one-frame latency). */
            halfwords = nitro_capture_contract_reference_frame(&contract, &job, dispcapcnt, 0, NULL, dots, gpu_pages,
                                                              src_pages);
            assert(halfwords == 128u * 128u);
            assert(nitro_capture_contract_barrier(&contract));
            for (x = 0; x < 128; x++) {
                uint16_t actual;
                unsigned a = (x + frame) & 31u;
                unsigned c = expected_channel(a, history[x] & 31u, fa, fb, 1, history[x] >> 15);
                history[x] = (uint16_t)(0x8000u | c | (c << 5) | (c << 10));
                memcpy(&actual, store.cpu + bank + x * 2u, 2);
                assert(actual == history[x]);
                checks++;
            }
        }
    }

    /* Nop transfers keep barrier green when classic capture already wrote CPU bytes. */
    {
        NitroCaptureContract *shared = nitro_capture_contract_install(nitro_capture_xfer_nop, nitro_capture_xfer_nop,
                                                                     NULL);
        NitroCaptureJob job;

        nitro_capture_contract_begin_epoch(shared, 100);
        assert(nitro_capture_contract_submit(shared, &job));
        assert(nitro_capture_contract_publish(shared, &job, cap | 12u | (4u << 8)));
        assert(nitro_capture_contract_barrier(shared));
        assert(shared->barriers == 1);
    }

    printf("Capture reference: %u exact CPU-window halfwords after publish/barrier, "
           "including 64 feedback epochs, pass\n",
           checks);
    return 0;
}
