// Page ownership for GPU-produced DS VRAM. No rendering and no implicit transfers: callbacks materialize
// exactly the requested version. Callers must cover direct/saved-pointer accesses before enabling ownership.
#ifndef FG_VRAM_OWNER_H
#define FG_VRAM_OWNER_H
#include <stddef.h>
#include <stdint.h>
#define FG_VRAM_OWNER_PAGES 41
#define FG_VRAM_OWNER_PAGE_SIZE 16384u
typedef struct FgVramVersion { uint64_t version,cpu,gpu; } FgVramVersion;
typedef int (*FgVramTransfer)(void *context,unsigned page,uint64_t version);
typedef struct FgVramOwner {
    FgVramVersion pages[FG_VRAM_OWNER_PAGES];
    FgVramTransfer upload,download;
    void *context;
    uint64_t gpuDirty;
    int busy;
} FgVramOwner;
void fg_vram_owner_init(FgVramOwner *owner,FgVramTransfer upload,FgVramTransfer download,void *context);
// Physical bank-storage byte offsets, not DS virtual addresses; remaps must preserve these identities.
// Read synchronizes the selected representation. Write also preserves partial pages, then invalidates the
// other representation. The caller must finish the write before any other owner operation.
// Failed operations never publish a new version. Successful prerequisite copies may remain valid on failure.
int fg_vram_owner_read(FgVramOwner *owner,size_t offset,size_t bytes,int gpu);
int fg_vram_owner_write(FgVramOwner *owner,size_t offset,size_t bytes,int gpu);
int fg_vram_owner_cpu_barrier(FgVramOwner *owner);
#endif
