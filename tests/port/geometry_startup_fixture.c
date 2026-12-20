#include <assert.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdint.h>

typedef int32_t s32;
typedef struct { pthread_mutex_t lock; pthread_cond_t cond; int token, initialized; } LightEvent;
typedef struct { pthread_t thread; } ThreadRecord;
typedef ThreadRecord *Thread;
#define RESET_ONESHOT 0
#define false 0

static LightEvent sGxStageBWake;
static ThreadRecord record;
static Thread sGxStageBThread, sGxThread = (Thread)1;
static volatile int sGxRunning = 1;
static pthread_mutex_t stateLock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t stateChanged = PTHREAD_COND_INITIALIZER;
static int waiting, entered, initialized, failCreate;
static void (*workerEntry)(void *);

static void NitroPort_CrashHandlerHere(void) {}
static int O3dsMode(void) { return 0; }
static void NitroPort_Log(const char *format, ...) { (void)format; }
static void LightEvent_Init(LightEvent *event, int reset) {
    (void)reset;
    if (event->initialized) {
        pthread_mutex_destroy(&event->lock);
        pthread_cond_destroy(&event->cond);
    }
    pthread_mutex_init(&event->lock, NULL);
    pthread_cond_init(&event->cond, NULL);
    event->token = 0;
    event->initialized = 1;
}
static void LightEvent_Wait(LightEvent *event) {
    pthread_mutex_lock(&stateLock);
    waiting = 1;
    pthread_cond_signal(&stateChanged);
    pthread_mutex_unlock(&stateLock);
    pthread_mutex_lock(&event->lock);
    while (!event->token) pthread_cond_wait(&event->cond, &event->lock);
    event->token = 0;
    pthread_mutex_unlock(&event->lock);
}
static void LightEvent_Signal(LightEvent *event) {
    pthread_mutex_lock(&event->lock);
    event->token = 1;
    pthread_cond_signal(&event->cond);
    pthread_mutex_unlock(&event->lock);
}
static void NitroPort_Gx3dStartStageB(void (*wait)(void), void (*wake)(void)) {
    assert(wait != NULL && wake != NULL);
    pthread_mutex_lock(&stateLock);
    initialized = 1;
    pthread_mutex_unlock(&stateLock);
}
static void NitroPort_Gx3dStageBMain(const volatile int *running) {
    assert(*running);
    pthread_mutex_lock(&stateLock);
    entered++;
    /* An eager worker must never enter the HAL loop before callbacks are installed. */
    assert(initialized);
    pthread_cond_signal(&stateChanged);
    pthread_mutex_unlock(&stateLock);
}
static void *run(void *arg) { workerEntry(arg); return NULL; }
static Thread threadCreate(void (*entry)(void *), void *arg, int size, int priority, int core, int detached) {
    (void)size; (void)priority; (void)core; (void)detached;
    if (failCreate) return NULL;
    workerEntry = entry;
    assert(pthread_create(&record.thread, NULL, run, arg) == 0);
    /* Force the problematic schedule: the child executes before threadCreate returns. */
    pthread_mutex_lock(&stateLock);
    while (!waiting && !entered) pthread_cond_wait(&stateChanged, &stateLock);
    pthread_mutex_unlock(&stateLock);
    return &record;
}

/* Actual startup wrappers extracted from the patched application. */
#include "geometry_startup.inc"

int main(void) {
    StartGeometryStageB(0x30);
    assert(pthread_join(record.thread, NULL) == 0);
    assert(waiting && initialized && entered == 1 && sGxStageBThread != NULL);
    initialized = entered = waiting = 0;
    failCreate = 1;
    StartGeometryStageB(0x30);
    assert(sGxStageBThread == NULL && initialized == 0 && entered == 0);
    return 0;
}
