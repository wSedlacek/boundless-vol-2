#include "vram_owner.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
typedef struct Store {FgVramOwner *owner;unsigned uploads,downloads;int fail,reenter;unsigned char *cpu,*gpu;} Store;
static int upload(void *context,unsigned page,uint64_t version) {
    Store *s=context;s->uploads++;assert(version==s->owner->pages[page].version);
    if(s->reenter)assert(!fg_vram_owner_write(s->owner,0,16384,0));
    if(!s->fail && s->cpu)memcpy(s->gpu+page*16384,s->cpu+page*16384,16384);
    return !s->fail;
}
static int download(void *context,unsigned page,uint64_t version) {
    Store *s=context;s->downloads++;assert(version==s->owner->pages[page].version);
    if(!s->fail && s->cpu)memcpy(s->cpu+page*16384,s->gpu+page*16384,16384);
    return !s->fail;
}
int main(void) {
    FgVramOwner owner;Store store={.owner=&owner};fg_vram_owner_init(&owner,upload,download,&store);
    assert(fg_vram_owner_read(&owner,0,16384,0) && store.downloads==0);
    assert(fg_vram_owner_read(&owner,0,16384,1) && store.uploads==1);
    assert(fg_vram_owner_read(&owner,0,16384,1) && store.uploads==1);
    // GPU replaces one whole page. CPU read must materialize it once, then all aliases see the same version.
    assert(fg_vram_owner_write(&owner,0,16384,1));
    assert(owner.pages[0].version==2 && owner.pages[0].cpu==1);
    assert(fg_vram_owner_read(&owner,4,1,0) && store.downloads==1);
    assert(fg_vram_owner_read(&owner,8,1,0) && store.downloads==1);
    // A partial overwrite preserves GPU-produced bytes outside the write.
    assert(fg_vram_owner_write(&owner,0,16384,1));
    assert(fg_vram_owner_write(&owner,4,1,0) && store.downloads==2);
    assert(owner.pages[0].cpu==4 && owner.pages[0].gpu==3);
    assert(fg_vram_owner_read(&owner,0,16384,1) && store.uploads==2);
    // Full replacement avoids an unnecessary download. Spanning writes preserve both border pages.
    assert(fg_vram_owner_write(&owner,0,2*16384,1));
    assert(fg_vram_owner_write(&owner,0,16384,0) && store.downloads==2);
    assert(fg_vram_owner_write(&owner,16383,2,0) && store.downloads==3);
    // Failure never commits any write versions, including a later page's failed prerequisite.
    assert(fg_vram_owner_write(&owner,0,2*16384,1));
    FgVramVersion before[2];memcpy(before,owner.pages,sizeof(before));store.fail=1;
    assert(!fg_vram_owner_write(&owner,1,16384,0));
    assert(!memcmp(before,owner.pages,sizeof(before)));store.fail=0;
    assert(fg_vram_owner_cpu_barrier(&owner));
    for(unsigned i=0;i<41;i++)assert(owner.pages[i].cpu==owner.pages[i].version);
    store.reenter=1;assert(fg_vram_owner_read(&owner,2*16384,16384,1));
    assert(!fg_vram_owner_read(&owner,(size_t)-1,2,0));
    assert(!fg_vram_owner_read(&owner,41*16384,1,0));
    assert(fg_vram_owner_read(&owner,41*16384,0,0));
    owner.pages[0].version=UINT64_MAX;assert(!fg_vram_owner_write(&owner,0,16384,1));
    size_t size=FG_VRAM_OWNER_PAGES*FG_VRAM_OWNER_PAGE_SIZE;
    store=(Store){.owner=&owner,.cpu=calloc(1,size),.gpu=calloc(1,size)};
    unsigned char *oracle=calloc(1,size);assert(store.cpu && store.gpu && oracle);
    fg_vram_owner_init(&owner,upload,download,&store);unsigned random=0x1738a5b9;
    for(unsigned trial=0;trial<20000;trial++) {
        random=random*1664525u+1013904223u;size_t offset=random%size;
        random=random*1664525u+1013904223u;size_t count=1+random%32768;
        if(count>size-offset)count=size-offset;
        int gpu=(trial%3)==0;unsigned char *bytes=gpu?store.gpu:store.cpu;
        if(trial%4) {
            assert(fg_vram_owner_write(&owner,offset,count,gpu));
            memset(bytes+offset,(unsigned char)trial,count);memset(oracle+offset,(unsigned char)trial,count);
        }else {
            assert(fg_vram_owner_read(&owner,offset,count,gpu));
            assert(!memcmp(bytes+offset,oracle+offset,count));
        }
    }
    assert(fg_vram_owner_cpu_barrier(&owner));assert(!memcmp(store.cpu,oracle,size));
    assert(fg_vram_owner_read(&owner,0,size,1));assert(!memcmp(store.gpu,oracle,size));
    free(store.cpu);free(store.gpu);free(oracle);
    puts("VRAM ownership: 20,000 mixed CPU/GPU byte-range operations match the complete memory oracle");
    puts("VRAM ownership: versions, preserved partial writes, whole-page replacement, failure, aliases, barriers and reentrancy pass");
    return 0;
}
