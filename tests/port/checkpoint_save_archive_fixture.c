#define _POSIX_C_SOURCE 200809L
#define NITRO_PORT_TEST_SAVE_ARCHIVE 1

#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef bool BOOL;
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
#define TRUE true
#define FALSE false

typedef int CARDResult;
typedef int CARDRequest;
typedef u32 CARDBackupType;

enum {
    CARD_RESULT_SUCCESS = 0,
    CARD_RESULT_FAILURE = 1,
    CARD_RESULT_NO_RESPONSE = 2,
    CARD_RESULT_UNSUPPORTED = 3,
};

enum {
    CARD_REQ_INIT = 0,
    CARD_REQ_IDENTIFY = 1,
    CARD_REQ_READ_BACKUP = 2,
    CARD_REQ_WRITE_BACKUP = 3,
    CARD_REQ_PROGRAM_BACKUP = 4,
    CARD_REQ_VERIFY_BACKUP = 5,
    CARD_REQ_ERASE_PAGE_BACKUP = 6,
    CARD_REQ_ERASE_SECTOR_BACKUP = 7,
    CARD_REQ_ERASE_SUBSECTOR_BACKUP = 8,
    CARD_REQ_ERASE_CHIP_BACKUP = 9,
    CARD_REQ_WRITE_STATUS = 10,
};

#define CARD_BACKUP_TYPE_FLASH_4MBITS_EX ((CARDBackupType)0x00ff1302u)
#define PXI_FIFO_TAG_FS 0

typedef struct {
    CARDBackupType type;
    u32 src;
    u32 dst;
    u32 len;
    CARDResult result;
} CARDiCommandArg;

static struct {
    CARDiCommandArg *cmd;
    u32 dst;
    u32 len;
} cardi_common;

static void NitroPort_Log(const char *fmt, ...) { (void)fmt; }
static void NitroPortPlatform_Sleep(u32 us) { (void)us; }
static u64 NitroPortPlatform_Nanoseconds(void) { return 0; }
static void NitroPort_Arm7Reply(int tag, u32 data, BOOL err) { (void)tag; (void)data; (void)err; }

/* Mock 3DS Title ARCHIVE_SAVEDATA backend (models Checkpoint-accessible save:/) */
static int sMockArchiveAvailable = 1;
static int sMockArchiveOpen = 0;
static int sMockArchiveHasFile = 0;
static int sMockArchiveFailWrite = 0;
static int sMockCommitCount = 0;
static int sMockInitCount = 0;
static u32 sMockArchiveSize = 0;
static unsigned char sMockArchiveData[1024u * 1024u];

static int NitroPortPlatform_SaveArchiveInit(uint32_t expectedBytes)
{
    sMockInitCount++;
    if (!sMockArchiveAvailable) {
        return 0;
    }
    sMockArchiveOpen = 1;
    (void)expectedBytes;
    return 1;
}

static int NitroPortPlatform_SaveArchiveRead(void *dst, uint32_t size)
{
    if (!sMockArchiveOpen) return -1;
    if (!sMockArchiveHasFile) return 0;
    if (sMockArchiveSize != size) return -1;
    memcpy(dst, sMockArchiveData, size);
    return 1;
}

static int NitroPortPlatform_SaveArchiveWrite(uint32_t offset, const void *src, uint32_t length, uint32_t totalSize)
{
    if (!sMockArchiveOpen || sMockArchiveFailWrite) return 0;
    if (offset > totalSize || length > totalSize - offset) return 0;
    if (!sMockArchiveHasFile) {
        memset(sMockArchiveData, 0, totalSize);
        sMockArchiveHasFile = 1;
        sMockArchiveSize = totalSize;
    }
    memcpy(sMockArchiveData + offset, src, length);
    sMockCommitCount++;
    return 1;
}

static int sMockRangeCalls = 0;
static uint32_t sMockLastRangeCount = 0;

static int NitroPortPlatform_SaveArchiveWriteRanges(const uint32_t *offsets, const uint32_t *lengths, uint32_t count,
                                                    const void *image, uint32_t totalSize)
{
    uint32_t i;
    if (!sMockArchiveOpen || sMockArchiveFailWrite || count == 0 || !offsets || !lengths || !image) return 0;
    for (i = 0; i < count; i++) {
        if (offsets[i] > totalSize || lengths[i] > totalSize - offsets[i]) return 0;
    }
    if (!sMockArchiveHasFile) {
        memset(sMockArchiveData, 0, totalSize);
        sMockArchiveHasFile = 1;
        sMockArchiveSize = totalSize;
    }
    for (i = 0; i < count; i++) {
        memcpy(sMockArchiveData + offsets[i], (const unsigned char *)image + offsets[i], lengths[i]);
    }
    sMockCommitCount++;
    sMockRangeCalls++;
    sMockLastRangeCount = count;
    return 1;
}

static void NitroPortPlatform_SaveArchiveClose(void)
{
    if (sMockArchiveOpen) {
        sMockArchiveOpen = 0;
    }
}

#include "port_card_body.inc"

static void read_file_exact(const char *path, unsigned char *buf, size_t n)
{
    FILE *f = fopen(path, "rb");
    assert(f != NULL);
    assert(fread(buf, 1, n, f) == n);
    assert(fgetc(f) == EOF);
    fclose(f);
}

static void write_file_exact(const char *path, const unsigned char *buf, size_t n)
{
    FILE *f = fopen(path, "wb");
    assert(f != NULL);
    assert(fwrite(buf, 1, n, f) == n);
    fclose(f);
}

int main(int argc, char **argv)
{
    static unsigned char check[SAVE_BYTES];
    static unsigned char payload[4096];
    const char *sdPath;

    assert(argc == 2);
    sdPath = argv[1];

    /* 1. Fresh CIA install: empty ARCHIVE_SAVEDATA, no SD save.
     *    Should create /save.sav filled with 0xFF, commit archive, and mirror to SD. */
    unlink(sdPath);
    sMockArchiveAvailable = 1;
    sMockArchiveHasFile = 0;
    sMockCommitCount = 0;
    NitroPort_SetSavePath(sdPath);
    assert(open_save());
    assert(sUseSaveArchive == TRUE);
    assert(sMockArchiveHasFile == 1);
    assert(sMockArchiveSize == SAVE_BYTES);
    assert(sMockCommitCount == 1);
    assert(sMockArchiveData[0] == 0xff && sMockArchiveData[SAVE_BYTES - 1] == 0xff);
    read_file_exact(sdPath, check, SAVE_BYTES);
    assert(memcmp(check, sMockArchiveData, SAVE_BYTES) == 0);

    /* 2. In-game save write: commits to ARCHIVE_SAVEDATA and updates SD mirror. */
    memset(payload, 0x5A, sizeof(payload));
    assert(write_save(0x1000, payload, sizeof(payload), FALSE, FALSE));
    assert(sMockCommitCount == 2);
    assert(memcmp(sMockArchiveData + 0x1000, payload, sizeof(payload)) == 0);
    read_file_exact(sdPath, check, SAVE_BYTES);
    assert(memcmp(check + 0x1000, payload, sizeof(payload)) == 0);
    NitroPort_CardShutdown();
    assert(sMockArchiveOpen == 0);

    /* 3. Checkpoint Restore: Checkpoint replaces /save.sav in ARCHIVE_SAVEDATA
     *    with an older backup (0x33) while SD still holds newer bytes (0x5A).
     *    Next launch MUST load 0x33 from ARCHIVE_SAVEDATA and sync SD mirror! */
    memset(sMockArchiveData, 0x33, SAVE_BYTES);
    sMockArchiveHasFile = 1;
    sMockArchiveSize = SAVE_BYTES;
    assert(open_save());
    assert(sUseSaveArchive == TRUE);
    assert(read_save(0x1000, check, 64));
    assert(check[0] == 0x33 && check[63] == 0x33);
    read_file_exact(sdPath, check, SAVE_BYTES);
    assert(check[0x1000] == 0x33 && check[0] == 0x33);
    NitroPort_CardShutdown();

    /* 4. Upgrade from older CIA / System Settings delete+reinstall:
     *    ARCHIVE_SAVEDATA is empty while SD has an existing player save (0x77).
     *    Must auto-migrate SD save into ARCHIVE_SAVEDATA and commit! */
    memset(check, 0x77, SAVE_BYTES);
    write_file_exact(sdPath, check, SAVE_BYTES);
    sMockArchiveHasFile = 0;
    sMockArchiveSize = 0;
    sMockCommitCount = 0;
    assert(open_save());
    assert(sUseSaveArchive == TRUE);
    assert(sMockArchiveHasFile == 1);
    assert(sMockCommitCount == 1);
    assert(sMockArchiveData[0] == 0x77 && sMockArchiveData[SAVE_BYTES - 1] == 0x77);
    assert(read_save(0, check, 16));
    assert(check[0] == 0x77);
    NitroPort_CardShutdown();

    /* 5. Write failure on ARCHIVE_SAVEDATA: returns FALSE and preserves archive state. */
    assert(open_save());
    sMockArchiveFailWrite = 1;
    memset(payload, 0xCC, sizeof(payload));
    assert(!write_save(0, payload, 256, FALSE, FALSE));
    assert(sImage[0] == 0x77);
    sMockArchiveFailWrite = 0;
    NitroPort_CardShutdown();

    /* 6. Fallback (.3dsx / PORT_DEBUG / SaveDataSize==0):
     *    ARCHIVE_SAVEDATA unavailable -> uses SD save directly without touching archive. */
    sMockArchiveAvailable = 0;
    memset(check, 0x42, SAVE_BYTES);
    write_file_exact(sdPath, check, SAVE_BYTES);
    assert(open_save());
    assert(sUseSaveArchive == FALSE);
    assert(read_save(0, check, 16));
    assert(check[0] == 0x42);
    memset(payload, 0x84, 256);
    assert(write_save(0, payload, 256, FALSE, FALSE));
    read_file_exact(sdPath, check, SAVE_BYTES);
    assert(check[0] == 0x84 && check[255] == 0x84);
    NitroPort_CardShutdown();

    /* 7. Batched multi-block save (models SaveControlInterrupt / full save):
     *    200+ scattered writes + interleaved reads/verifies across non-contiguous
     *    regions must trigger ZERO commits until NitroPort_CardEndBatch(), then
     *    coalesce into ONE ARCHIVE_SAVEDATA commit + ONE SD mirror sync. */
    sMockArchiveAvailable = 1;
    sMockArchiveHasFile = 1;
    sMockArchiveSize = SAVE_BYTES;
    memset(sMockArchiveData, 0x11, SAVE_BYTES);
    sMockCommitCount = 0;
    sMockRangeCalls = 0;
    sMockLastRangeCount = 0;
    assert(open_save());
    assert(sUseSaveArchive == TRUE);
    NitroPort_CardBeginBatch();
    {
        unsigned i;
        unsigned char page[256];
        for (i = 0; i < 64; i++) {
            memset(page, (unsigned char)(0x20 + i), sizeof(page));
            assert(write_save(i * 256u, page, sizeof(page), FALSE, FALSE));
            assert(verify_save(i * 256u, page, sizeof(page)));
        }
        /* Non-contiguous high region (models Boundless ext save or backup copy). */
        for (i = 0; i < 16; i++) {
            u32 off = SAVE_BYTES - 0x4000u + i * 256u;
            memset(page, (unsigned char)(0xA0 + i), sizeof(page));
            assert(write_save(off, page, sizeof(page), FALSE, FALSE));
            assert(read_save(off, check, sizeof(page)));
            assert(memcmp(check, page, sizeof(page)) == 0);
        }
        /* Nested batch (models SaveData_DualSaveStep): inner EndBatch must NOT commit. */
        NitroPort_CardBeginBatch();
        memset(page, 0xEE, sizeof(page));
        assert(write_save(0x20000u, page, sizeof(page), FALSE, FALSE));
        assert(NitroPort_CardEndBatch() == 1);
        assert(sMockCommitCount == 0);
    }
    assert(sMockCommitCount == 0);
    assert(NitroPort_CardEndBatch() == 1);
    assert(sMockCommitCount == 1);
    assert(sMockRangeCalls == 1);
    assert(sMockLastRangeCount == 3u);
    assert(sMockArchiveData[0] == 0x20 && sMockArchiveData[63 * 256u] == (0x20 + 63));
    assert(sMockArchiveData[0x20000u] == 0xEE);
    assert(sMockArchiveData[SAVE_BYTES - 0x4000u] == 0xA0);
    assert(sMockArchiveData[0x10000u] == 0x11); /* untouched middle stays intact */
    read_file_exact(sdPath, check, SAVE_BYTES);
    assert(memcmp(check, sMockArchiveData, SAVE_BYTES) == 0);

    /* 8. Mid-batch NitroPort_CardFlush (HOME suspend) flushes immediately while
     *    keeping the batch active for subsequent writes; EndBatch error rolls back. */
    NitroPort_CardBeginBatch();
    memset(payload, 0x99, 256);
    assert(write_save(0x4000u, payload, 256, FALSE, FALSE));
    assert(sMockCommitCount == 1);
    NitroPort_CardFlush();
    assert(sMockCommitCount == 2);
    assert(sMockArchiveData[0x4000u] == 0x99);
    sMockArchiveFailWrite = 1;
    memset(payload, 0xDD, 256);
    assert(write_save(0x4000u, payload, 256, FALSE, FALSE));
    assert(NitroPort_CardEndBatch() == 0);
    assert(sImage[0x4000u] == 0x99); /* rolled back to last committed archive */
    sMockArchiveFailWrite = 0;
    NitroPort_CardShutdown();

    /* Ensure NitroPort_CardSavePath still reports the SD path (required by LiveSync). */
    assert(strcmp(NitroPort_CardSavePath(), sdPath) == 0);
    return 0;
}
