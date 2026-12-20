#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <string.h>
#include <nitro_port_gx3d_texture.h>

unsigned char NitroPort_IoReg[0x1000];
unsigned char NitroPort_LcdcVram[0xA4000];
extern void NitroPort_TexLoadBegin(unsigned mask);
extern void NitroPort_TexLoadEnd(unsigned mask);

void NitroPort_TexVramGenBump(void) {}

static pthread_mutex_t banks = PTHREAD_MUTEX_INITIALIZER;
static pthread_mutex_t schedule = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t changed = PTHREAD_COND_INITIALIZER;
static int requested, blocked, remapped, release_upload, inject;
static unsigned upload_mask;

void NitroPortPlatform_Lock(int32_t *lock)
{
    (void)lock;
    if (pthread_mutex_trylock(&banks) == 0) return;
    pthread_mutex_lock(&schedule);
    blocked = 1;
    pthread_cond_broadcast(&changed);
    pthread_mutex_unlock(&schedule);
    pthread_mutex_lock(&banks);
}

void NitroPortPlatform_Unlock(int32_t *lock)
{
    (void)lock;
    pthread_mutex_unlock(&banks);
}

void snapshot_test_interleave(void)
{
    if (!inject) return;
    pthread_mutex_lock(&schedule);
    requested = 1;
    pthread_cond_broadcast(&changed);
    while (!blocked && !remapped) pthread_cond_wait(&changed, &schedule);
    pthread_mutex_unlock(&schedule);
}

static void *upload(void *unused)
{
    (void)unused;
    pthread_mutex_lock(&schedule);
    while (!requested) pthread_cond_wait(&changed, &schedule);
    pthread_mutex_unlock(&schedule);
    NitroPort_TexLoadBegin(upload_mask);
    if (upload_mask & 1u) {
        NitroPort_IoReg[0x240] = 0x80;
        NitroPort_IoReg[0x241] = 0x80;
    }
    if (upload_mask & 2u) NitroPort_IoReg[0x244] = 0x80;
    pthread_mutex_lock(&schedule);
    remapped = 1;
    pthread_cond_broadcast(&changed);
    while (!release_upload) pthread_cond_wait(&changed, &schedule);
    pthread_mutex_unlock(&schedule);
    if (upload_mask & 1u) {
        NitroPort_IoReg[0x240] = 0x83;
        NitroPort_IoReg[0x241] = 0x8b;
    }
    if (upload_mask & 2u) NitroPort_IoReg[0x244] = 0x83;
    NitroPort_TexLoadEnd(upload_mask);
    return NULL;
}

static void check_banks(void)
{
    NitroGx3dTexBanks mapped;
    NitroPort_Gx3dMapTextureBanks(&mapped);
    assert(mapped.texture[0] == NitroPort_LcdcVram);
    assert(mapped.texture[1] == NitroPort_LcdcVram + 0x20000);
    assert(mapped.palette[0] == NitroPort_LcdcVram + 0x80000);
    assert(mapped.palette[3] == NitroPort_LcdcVram + 0x8c000);
}

int main(void)
{
    unsigned mask;
    for (mask = 1; mask <= 3; mask++) {
        pthread_t writer;
        memset(NitroPort_IoReg, 0, sizeof(NitroPort_IoReg));
        NitroPort_IoReg[0x240] = 0x83;
        NitroPort_IoReg[0x241] = 0x8b;
        NitroPort_IoReg[0x244] = 0x83;
        requested = blocked = remapped = release_upload = 0;
        upload_mask = mask;
        inject = 1;
        assert(pthread_create(&writer, NULL, upload, NULL) == 0);
        check_banks();
        inject = 0;
        pthread_mutex_lock(&schedule);
        while (!remapped) pthread_cond_wait(&changed, &schedule);
        pthread_mutex_unlock(&schedule);
        check_banks(); /* Saved mappings must remain visible during upload. */
        pthread_mutex_lock(&schedule);
        release_upload = 1;
        pthread_cond_broadcast(&changed);
        pthread_mutex_unlock(&schedule);
        assert(pthread_join(writer, NULL) == 0);
        check_banks();
    }
    /* Genuine removal must not retain a stale texture mapping. */
    {
        NitroGx3dTexBanks mapped;
        memset(NitroPort_IoReg, 0, sizeof(NitroPort_IoReg));
        NitroPort_Gx3dMapTextureBanks(&mapped);
        assert(mapped.texture[0] == NULL && mapped.palette[0] == NULL);
    }
    return 0;
}
