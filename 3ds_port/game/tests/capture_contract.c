#include "capture_contract.h"
#include <string.h>

static NitroCaptureContract sShared;

int nitro_capture_xfer_nop(void *context, unsigned page, uint64_t version)
{
    (void)context;
    (void)page;
    (void)version;
    return 1;
}

void nitro_capture_contract_init(NitroCaptureContract *contract, FgVramTransfer upload, FgVramTransfer download,
                                 void *context)
{
    if (!contract) {
        return;
    }
    memset(contract, 0, sizeof(*contract));
    fg_vram_owner_init(&contract->owner, upload, download, context);
    contract->ready = 1;
}

NitroCaptureContract *nitro_capture_contract_install(FgVramTransfer upload, FgVramTransfer download, void *context)
{
    nitro_capture_contract_init(&sShared, upload, download, context);
    return &sShared;
}

NitroCaptureContract *nitro_capture_contract_shared(void)
{
    return sShared.ready ? &sShared : NULL;
}

void nitro_capture_contract_begin_epoch(NitroCaptureContract *contract, NitroCaptureEpoch epoch)
{
    if (!contract || !contract->ready) {
        return;
    }
    /* Epochs advance monotonically; a jump still publishes the new stamp. */
    if (epoch >= contract->epoch) {
        contract->epoch = epoch;
    }
}

int nitro_capture_contract_submit(NitroCaptureContract *contract, NitroCaptureJob *job)
{
    if (!contract || !contract->ready || !job) {
        return 0;
    }
    job->epoch = contract->epoch;
    job->mandatory = 1;
    job->done = 0;
    job->published = 0;
    job->dispcapcnt = 0;
    contract->submitted++;
    contract->pending++;
    return 1;
}

int nitro_capture_contract_complete(NitroCaptureContract *contract, NitroCaptureJob *job)
{
    if (!contract || !contract->ready || !job || job->done) {
        return 0;
    }
    /* Ordering: refuse completing a job from a future epoch. */
    if (job->epoch > contract->epoch) {
        return 0;
    }
    job->done = 1;
    if (contract->pending > 0) {
        contract->pending--;
    }
    contract->completed++;
    return 1;
}

int nitro_capture_contract_wait(NitroCaptureContract *contract, NitroCaptureJob *job)
{
    if (!contract || !contract->ready || !job) {
        return 0;
    }
    if (!job->done) {
        /* Stub fence: immediate completion stands in for a GPU wait. */
        if (!nitro_capture_contract_complete(contract, job)) {
            return 0;
        }
        contract->waited++;
    }
    return 1;
}

size_t nitro_capture_dest_offset(uint32_t dispcapcnt)
{
    unsigned bank = (dispcapcnt >> 16) & 3u;
    unsigned block = (dispcapcnt >> 18) & 3u;

    return (size_t)bank * NITRO_CAPTURE_BANK_BYTES + (size_t)block * 0x8000u;
}

size_t nitro_capture_dest_bytes(uint32_t dispcapcnt)
{
    static const unsigned widths[4] = {128u, 256u, 256u, 256u};
    static const unsigned heights[4] = {128u, 64u, 128u, 192u};
    unsigned size = (dispcapcnt >> 20) & 3u;

    return (size_t)widths[size] * (size_t)heights[size] * 2u;
}

static void capture_size(uint32_t dispcapcnt, unsigned *width, unsigned *height)
{
    static const unsigned widths[4] = {128u, 256u, 256u, 256u};
    static const unsigned heights[4] = {128u, 64u, 128u, 192u};
    unsigned size = (dispcapcnt >> 20) & 3u;

    *width = widths[size];
    *height = heights[size];
}

static int publish_range(NitroCaptureContract *contract, size_t offset, size_t bytes)
{
    size_t bank = offset / NITRO_CAPTURE_BANK_BYTES;
    size_t bank_base = bank * NITRO_CAPTURE_BANK_BYTES;
    size_t bank_end = bank_base + NITRO_CAPTURE_BANK_BYTES;
    size_t end = offset + bytes;

    if (end <= bank_end) {
        return fg_vram_owner_write(&contract->owner, offset, bytes, 1);
    }
    /* Hardware wraps within the bank; publish both segments. */
    if (!fg_vram_owner_write(&contract->owner, offset, bank_end - offset, 1)) {
        return 0;
    }
    return fg_vram_owner_write(&contract->owner, bank_base, end - bank_end, 1);
}

int nitro_capture_contract_publish(NitroCaptureContract *contract, NitroCaptureJob *job, uint32_t dispcapcnt)
{
    size_t offset, bytes;

    if (!contract || !contract->ready || !job) {
        return 0;
    }
    if (!(dispcapcnt & 0x80000000u)) {
        return 0;
    }
    if (!job->done && !nitro_capture_contract_complete(contract, job)) {
        return 0;
    }
    offset = nitro_capture_dest_offset(dispcapcnt);
    bytes = nitro_capture_dest_bytes(dispcapcnt);
    if (!bytes || !publish_range(contract, offset, bytes)) {
        return 0;
    }
    job->published = 1;
    job->dispcapcnt = dispcapcnt;
    contract->published++;
    return 1;
}

int nitro_capture_contract_cpu_observe(NitroCaptureContract *contract, NitroCaptureJob *job, uint32_t dispcapcnt)
{
    size_t offset, bytes;

    if (!contract || !contract->ready || !job) {
        return 0;
    }
    /* Deadline: bytes must be owned/synced before the CPU snapshot reads them. */
    if (!nitro_capture_contract_wait(contract, job)) {
        return 0;
    }
    if (!job->published) {
        /* Observe of an unpublished job still requires a prior publish. */
        return 0;
    }
    if (dispcapcnt != 0 && job->dispcapcnt != 0 && dispcapcnt != job->dispcapcnt) {
        return 0;
    }
    if (dispcapcnt == 0) {
        dispcapcnt = job->dispcapcnt;
    }
    offset = nitro_capture_dest_offset(dispcapcnt);
    bytes = nitro_capture_dest_bytes(dispcapcnt);
    return fg_vram_owner_read(&contract->owner, offset, bytes, 0);
}

int nitro_capture_contract_game_write(NitroCaptureContract *contract, size_t offset, size_t bytes)
{
    if (!contract || !contract->ready) {
        return 0;
    }
    return fg_vram_owner_write(&contract->owner, offset, bytes, 0);
}

int nitro_capture_contract_barrier(NitroCaptureContract *contract)
{
    if (!contract || !contract->ready) {
        return 0;
    }
    /* §6.6 deadline: snapshot must not cross a frame with unfinished capture. */
    if (contract->pending != 0) {
        contract->waited++;
        return 0;
    }
    if (!fg_vram_owner_cpu_barrier(&contract->owner)) {
        return 0;
    }
    contract->barriers++;
    return 1;
}

unsigned nitro_capture_contract_reference_frame(NitroCaptureContract *contract, NitroCaptureJob *job,
                                                uint32_t dispcapcnt, uint32_t dispcnt, const uint32_t *source_a,
                                                const uint32_t *lines_3d, uint8_t *const dest_pages[NITRO_CAPTURE_BANK_PAGES],
                                                const uint8_t *const src_b_pages[NITRO_CAPTURE_BANK_PAGES])
{
    unsigned width, height, line, halfwords = 0;

    if (!contract || !contract->ready || !job || !dest_pages) {
        return 0;
    }
    if (!(dispcapcnt & 0x80000000u) || job->done || job->published) {
        return 0;
    }
    capture_size(dispcapcnt, &width, &height);
    for (line = 0; line < height; line++) {
        const uint32_t *row_a = source_a != NULL ? source_a + (size_t)line * 256u : NULL;
        const uint32_t *row_3d = lines_3d != NULL ? lines_3d + (size_t)line * 256u : NULL;

        if (nitro_capture_line(dispcapcnt, dispcnt, (int)line, row_a, row_3d, dest_pages, src_b_pages) != width) {
            return 0;
        }
        halfwords += width;
    }
    if (!nitro_capture_contract_publish(contract, job, dispcapcnt)) {
        return 0;
    }
    return halfwords;
}
