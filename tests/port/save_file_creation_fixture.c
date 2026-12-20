#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define SAVE_BYTES (512u * 1024u)
#define TRUE true
#define FALSE false
typedef bool BOOL;
typedef unsigned char u8;
typedef unsigned int u32;

static int convert_old_save(u8 *image) { (void)image; return 0; }
static BOOL store(u32 offset, u32 length) { (void)offset; (void)length; return TRUE; }
static void NitroPort_Log(const char *format, ...) { (void)format; }

static const char *sSavePath;
static FILE *sSave;
static unsigned char sImage[SAVE_BYTES];
static int update_open_error;
static bool fail_initial_write;

static FILE *test_fopen(const char *path, const char *mode)
{
    if (update_open_error && strcmp(mode, "r+b") == 0) {
        errno = update_open_error;
        return NULL;
    }
    return fopen(path, mode);
}

static size_t test_fwrite(const void *data, size_t size, size_t count, FILE *stream)
{
    return fwrite(data, size, fail_initial_write ? count / 2 : count, stream);
}

#define fopen test_fopen
#define fwrite test_fwrite
#include "save_file_creation.inc"
#undef fwrite
#undef fopen

int main(int argc, char **argv)
{
    assert(argc == 2);
    sSavePath = argv[1];

    fail_initial_write = true;
    assert(!open_save());
    assert(sSave == NULL);
    assert(access(sSavePath, F_OK) == -1 && errno == ENOENT);

    fail_initial_write = false;
    assert(open_save());
    assert(sImage[0] == 0xff && sImage[SAVE_BYTES - 1] == 0xff);
    assert(fseek(sSave, 0, SEEK_SET) == 0);
    assert(fputc(0x4a, sSave) == 0x4a);
    close_save();

    update_open_error = EACCES;
    assert(!open_save());
    update_open_error = ENOENT;
    assert(!open_save());
    update_open_error = 0;
    assert(open_save());
    assert(sImage[0] == 0x4a && sImage[SAVE_BYTES - 1] == 0xff);
    close_save();
    return 0;
}
