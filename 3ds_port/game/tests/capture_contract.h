/* Capture contract (ARCHITECTURE §6.6): epochs, mandatory jobs, VRAM ownership.
 * Host-testable; resident publishes dest ownership and barriers after classic capture. */
#ifndef NITRO_CAPTURE_CONTRACT_H
#define NITRO_CAPTURE_CONTRACT_H
#include "capture_arith.h"
#include "vram_owner.h"
#include <stddef.h>
#include <stdint.h>

typedef uint64_t NitroCaptureEpoch;

typedef struct NitroCaptureJob {
    NitroCaptureEpoch epoch;
    int mandatory; /* never drop; wait on fence if late */
    int done;
    int published; /* GPU ownership published for DISPCAPCNT dest */
    uint32_t dispcapcnt;
} NitroCaptureJob;

typedef struct NitroCaptureContract {
    FgVramOwner owner;
    NitroCaptureEpoch epoch;
    unsigned submitted;
    unsigned completed;
    unsigned waited;
    unsigned published;
    unsigned pending; /* submitted but not yet completed */
    unsigned barriers; /* successful frame-boundary CPU barriers */
    int ready;
} NitroCaptureContract;

#define NITRO_CAPTURE_BANK_BYTES (128u * 1024u)

/* Bookkeeping-only transfers: classic CaptureWithRegs already wrote the CPU window. */
int nitro_capture_xfer_nop(void *context, unsigned page, uint64_t version);

void nitro_capture_contract_init(NitroCaptureContract *contract, FgVramTransfer upload, FgVramTransfer download,
                                 void *context);
/* Install the process-wide contract used by ComposeInit / CaptureService. */
NitroCaptureContract *nitro_capture_contract_install(FgVramTransfer upload, FgVramTransfer download, void *context);
NitroCaptureContract *nitro_capture_contract_shared(void);

/* Advance the game V-blank epoch. Jobs of earlier epochs must complete first. */
void nitro_capture_contract_begin_epoch(NitroCaptureContract *contract, NitroCaptureEpoch epoch);
/* Queue a mandatory capture for the current epoch. Returns 0 if contract is unusable. */
int nitro_capture_contract_submit(NitroCaptureContract *contract, NitroCaptureJob *job);
/* Mark completion in epoch order; waiting counts toward the miss-deadline gate. */
int nitro_capture_contract_complete(NitroCaptureContract *contract, NitroCaptureJob *job);
int nitro_capture_contract_wait(NitroCaptureContract *contract, NitroCaptureJob *job);

/* GBATEK / capture_arith dest layout: bank*(128 KiB) + block*0x8000. */
size_t nitro_capture_dest_offset(uint32_t dispcapcnt);
size_t nitro_capture_dest_bytes(uint32_t dispcapcnt);

/* After classic/GPU capture bytes land: complete the job and mark dest GPU-owned. */
int nitro_capture_contract_publish(NitroCaptureContract *contract, NitroCaptureJob *job, uint32_t dispcapcnt);
/* CPU consumer before reading dest: wait on the capture fence, then CPU-sync pages. */
int nitro_capture_contract_cpu_observe(NitroCaptureContract *contract, NitroCaptureJob *job, uint32_t dispcapcnt);
/* Game write into a captured bank reclaiming CPU ownership (§6.6 "game writes win"). */
int nitro_capture_contract_game_write(NitroCaptureContract *contract, size_t offset, size_t bytes);

/* Frame-boundary CPU sync of every GPU-dirty page. Fails while captures are still pending. */
int nitro_capture_contract_barrier(NitroCaptureContract *contract);

/* CPU-reference capture: blend every DISPCAPCNT line into dest bank pages, then publish.
 * GPU capture must match these bytes. Returns captured halfword count, or 0. */
unsigned nitro_capture_contract_reference_frame(NitroCaptureContract *contract, NitroCaptureJob *job,
                                                uint32_t dispcapcnt, uint32_t dispcnt, const uint32_t *source_a,
                                                const uint32_t *lines_3d, uint8_t *const dest_pages[NITRO_CAPTURE_BANK_PAGES],
                                                const uint8_t *const src_b_pages[NITRO_CAPTURE_BANK_PAGES]);

#endif
