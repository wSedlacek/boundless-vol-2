#include "vram_owner.h"
#include <string.h>
void fg_vram_owner_init(FgVramOwner *o,FgVramTransfer upload,FgVramTransfer download,void *context) {
    memset(o,0,sizeof(*o));o->upload=upload;o->download=download;o->context=context;
    for(unsigned i=0;i<FG_VRAM_OWNER_PAGES;i++)o->pages[i]=(FgVramVersion){1,1,0};
}
static int bounds(size_t offset,size_t bytes) {
    size_t size=FG_VRAM_OWNER_PAGES*FG_VRAM_OWNER_PAGE_SIZE;
    return offset<=size && bytes<=size-offset;
}
static int sync_page(FgVramOwner *o,unsigned page,int gpu) {
    FgVramVersion *p=&o->pages[page];uint64_t *valid=gpu?&p->gpu:&p->cpu;
    if(*valid==p->version)return 1;
    FgVramTransfer transfer=gpu?o->upload:o->download;
    if(!transfer || !transfer(o->context,page,p->version))return 0;
    *valid=p->version;if(!gpu)o->gpuDirty&=~(UINT64_C(1)<<page);return 1;
}
static int access_range(FgVramOwner *o,size_t offset,size_t bytes,int gpu,int write) {
    if(!o || o->busy || !bounds(offset,bytes))return 0;
    if(!bytes)return 1;
    o->busy=1;unsigned first=(unsigned)(offset/FG_VRAM_OWNER_PAGE_SIZE);
    unsigned last=(unsigned)((offset+bytes-1)/FG_VRAM_OWNER_PAGE_SIZE);int ok=0;
    // Complete all prerequisites before publishing any write version. Full-page replacement needs no copy
    // of discarded bytes; the backend must still fence/recycle the old physical GPU allocation safely.
    for(unsigned page=first;page<=last;page++) {
        size_t start=page*FG_VRAM_OWNER_PAGE_SIZE,end=start+FG_VRAM_OWNER_PAGE_SIZE;
        int full=offset<=start && offset+bytes>=end;
        if(write && o->pages[page].version==UINT64_MAX)goto done;
        if((!write || !full) && !sync_page(o,page,gpu))goto done;
    }
    if(write)for(unsigned page=first;page<=last;page++) {
        FgVramVersion *p=&o->pages[page];p->version++;
        if(gpu){p->gpu=p->version;o->gpuDirty|=UINT64_C(1)<<page;}
        else {p->cpu=p->version;o->gpuDirty&=~(UINT64_C(1)<<page);}
    }
    ok=1;
done:o->busy=0;return ok;
}
int fg_vram_owner_read(FgVramOwner *o,size_t offset,size_t bytes,int gpu) {
    return access_range(o,offset,bytes,gpu!=0,0);
}
int fg_vram_owner_write(FgVramOwner *o,size_t offset,size_t bytes,int gpu) {
    return access_range(o,offset,bytes,gpu!=0,1);
}
int fg_vram_owner_cpu_barrier(FgVramOwner *o) {
    if(!o || o->busy)return 0;
    if(!o->gpuDirty)return 1;
    return fg_vram_owner_read(o,0,FG_VRAM_OWNER_PAGES*FG_VRAM_OWNER_PAGE_SIZE,0);
}
