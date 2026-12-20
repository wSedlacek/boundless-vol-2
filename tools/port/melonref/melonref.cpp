// melonref: the DS's own picture, frame by frame, for stage D (docs/PIPELINE_PORT.md).
//
// Drives melonDS's emulation core (built from its public source beneath ignored build/refs/melonds) with a script
// of held keys, from a cartridge image and a save the user has, and writes both screens of each frame in a range
// as raw 32-bit pixels (256 x 384 a frame: the upper screen, then the lower) for ffmpeg. Nothing it reads or
// writes is put in the repository: the ROM, the save and the frames stay where the caller puts them.
//
//   melonref <rom.nds> <save.sav> <script> <out.raw> [first last] [YYYY-MM-DD-HH-MM]
//
// Input updates are counted at GFL_HIDUpdate entry, never inferred from the resettable byte counter.
// MELONREF_LEGACY_COUNTER=1 retains the old observer only for diagnosing historical recordings.
// MELONREF_LOAD=<file> goes on from a savestate this tool wrote with MELONREF_SAVE=<file> (at the script's end).
// MELONREF_SAVE_IMAGE=<file> exports the final cartridge SRAM to a separate new file.
// MELONREF_FINAL_FRAME=<file> writes one final raw frame for a semantic checkpoint.
// MELONREF_GAME_CLOCK=YYYY-MM-DD-HH-MM advances an explicit test clock on game frames,
// matching a resident debug replay's clock.txt. The ordinary reference RTC is unchanged otherwise.
//
// The script: one step a line, "<frames> <keys>": keys held for that many frames, as A B SELECT START RIGHT LEFT
// UP DOWN R L X Y joined with '+', or '-' for none ('#' starts a comment). A step's frames are the game's (its key
// reads, as the port's scripted playback counts them); first..last (inclusive) are the DS frames written, all of
// them if left out. The clock is set to the given local
// time (the game's lighting and its seasons follow it), else to the host's.
#include <chrono>
#include "../replay_clock.h"
#include "../replay_frames.h"
#include <charconv>
#include <condition_variable>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <new>
#include <ctime>
#include <fstream>
#include <filesystem>
#include <functional>
#include <memory>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

#include "NDS.h"
#include "NDSCart.h"
#include "Platform.h"
#include "GPU_Soft.h"
#include "Savestate.h"
#include "sha1/sha1.hpp"

using namespace melonDS;

namespace melonDS {
extern u32 ARM9ObservedAddress;
extern std::function<void()> ARM9InstructionObserver;
extern std::function<void(u32, u32, unsigned, unsigned)> ARM9DisplayWriteObserver;
extern std::function<void(u32, unsigned, unsigned)> ARM9VideoWriteObserver;
}

namespace melonDS::Platform
{
void SignalStop(StopReason, void *) {}
std::string GetLocalFilePath(const std::string &filename) { return filename; }
FileHandle *OpenFile(const std::string &path, FileMode mode)
{
    std::string m;
    if (mode & FileMode::Read && mode & FileMode::Write)
        m = (mode & FileMode::Preserve) ? "r+" : "w+";
    else if (mode & FileMode::Write)
        m = (mode & FileMode::Append) ? "a" : "w";
    else
        m = "r";
    if (!(mode & FileMode::Text))
        m += "b";
    return reinterpret_cast<FileHandle *>(std::fopen(path.c_str(), m.c_str()));
}
FileHandle *OpenLocalFile(const std::string &path, FileMode mode) { return OpenFile(path, mode); }
bool FileExists(const std::string &name)
{
    FILE *f = std::fopen(name.c_str(), "rb");
    if (f)
        std::fclose(f);
    return f != nullptr;
}
bool LocalFileExists(const std::string &name) { return FileExists(name); }
bool CheckFileWritable(const std::string &) { return false; }
bool CheckLocalFileWritable(const std::string &) { return false; }
bool CloseFile(FileHandle *file) { return std::fclose(reinterpret_cast<FILE *>(file)) == 0; }
bool IsEndOfFile(FileHandle *file) { return std::feof(reinterpret_cast<FILE *>(file)) != 0; }
bool FileReadLine(char *str, int count, FileHandle *file)
{
    return std::fgets(str, count, reinterpret_cast<FILE *>(file)) != nullptr;
}
u64 FilePosition(FileHandle *file) { return std::ftell(reinterpret_cast<FILE *>(file)); }
bool FileSeek(FileHandle *file, s64 offset, FileSeekOrigin origin)
{
    int o = origin == FileSeekOrigin::Start ? SEEK_SET : origin == FileSeekOrigin::Current ? SEEK_CUR : SEEK_END;
    return std::fseek(reinterpret_cast<FILE *>(file), offset, o) == 0;
}
void FileRewind(FileHandle *file) { std::rewind(reinterpret_cast<FILE *>(file)); }
u64 FileRead(void *data, u64 size, u64 count, FileHandle *file)
{
    return std::fread(data, size, count, reinterpret_cast<FILE *>(file));
}
bool FileFlush(FileHandle *file) { return std::fflush(reinterpret_cast<FILE *>(file)) == 0; }
u64 FileWrite(const void *data, u64 size, u64 count, FileHandle *file)
{
    return std::fwrite(data, size, count, reinterpret_cast<FILE *>(file));
}
u64 FileWriteFormatted(FileHandle *file, const char *fmt, ...)
{
    va_list args;
    va_start(args, fmt);
    int n = std::vfprintf(reinterpret_cast<FILE *>(file), fmt, args);
    va_end(args);
    return n < 0 ? 0 : (u64)n;
}
u64 FileLength(FileHandle *file)
{
    FILE *f = reinterpret_cast<FILE *>(file);
    long at = std::ftell(f);
    std::fseek(f, 0, SEEK_END);
    long len = std::ftell(f);
    std::fseek(f, at, SEEK_SET);
    return (u64)len;
}
void Log(LogLevel level, const char *fmt, ...)
{
    if (level < LogLevel::Warn)
        return;
    va_list args;
    va_start(args, fmt);
    std::vfprintf(stderr, fmt, args);
    va_end(args);
}

struct Thread
{
    std::thread t;
};
Thread *Thread_Create(std::function<void()> func) { return new Thread{std::thread(std::move(func))}; }
void Thread_Free(Thread *thread)
{
    if (thread->t.joinable())
        thread->t.detach();
    delete thread;
}
void Thread_Wait(Thread *thread)
{
    if (thread->t.joinable())
        thread->t.join();
}

struct Semaphore
{
    std::mutex m;
    std::condition_variable cv;
    int count = 0;
};
Semaphore *Semaphore_Create() { return new Semaphore; }
void Semaphore_Free(Semaphore *sema) { delete sema; }
void Semaphore_Reset(Semaphore *sema)
{
    std::lock_guard<std::mutex> l(sema->m);
    sema->count = 0;
}
void Semaphore_Wait(Semaphore *sema)
{
    std::unique_lock<std::mutex> l(sema->m);
    sema->cv.wait(l, [sema] { return sema->count > 0; });
    sema->count--;
}
bool Semaphore_TryWait(Semaphore *sema, int timeout_ms)
{
    std::unique_lock<std::mutex> l(sema->m);
    if (!sema->cv.wait_for(l, std::chrono::milliseconds(timeout_ms), [sema] { return sema->count > 0; }))
        return false;
    sema->count--;
    return true;
}
void Semaphore_Post(Semaphore *sema, int count)
{
    {
        std::lock_guard<std::mutex> l(sema->m);
        sema->count += count;
    }
    sema->cv.notify_all();
}

struct Mutex
{
    std::mutex m;
};
Mutex *Mutex_Create() { return new Mutex; }
void Mutex_Free(Mutex *mutex) { delete mutex; }
void Mutex_Lock(Mutex *mutex) { mutex->m.lock(); }
void Mutex_Unlock(Mutex *mutex) { mutex->m.unlock(); }
bool Mutex_TryLock(Mutex *mutex) { return mutex->m.try_lock(); }

void Sleep(u64 usecs) { std::this_thread::sleep_for(std::chrono::microseconds(usecs)); }
u64 GetMSCount()
{
    return std::chrono::duration_cast<std::chrono::milliseconds>(
               std::chrono::steady_clock::now().time_since_epoch()).count();
}
u64 GetUSCount()
{
    return std::chrono::duration_cast<std::chrono::microseconds>(
               std::chrono::steady_clock::now().time_since_epoch()).count();
}

// (the save stays as it was: the game's writes go nowhere)
void WriteNDSSave(const u8 *, u32, u32, u32, void *) {}
void WriteGBASave(const u8 *, u32, u32, u32, void *) {}
void WriteFirmware(const Firmware &, u32, u32, void *) {}
void WriteDateTime(int, int, int, int, int, int, void *) {}

void MP_Begin(void *) {}
void MP_End(void *) {}
int MP_SendPacket(u8 *, int, u64, void *) { return 0; }
int MP_RecvPacket(u8 *, u64 *, void *) { return 0; }
int MP_SendCmd(u8 *, int, u64, void *) { return 0; }
int MP_SendReply(u8 *, int, u64, u16, void *) { return 0; }
int MP_SendAck(u8 *, int, u64, void *) { return 0; }
int MP_RecvHostPacket(u8 *, u64 *, void *) { return 0; }
u16 MP_RecvReplies(u8 *, u64, u16, void *) { return 0; }
int Net_SendPacket(u8 *, int, void *) { return 0; }
int Net_RecvPacket(u8 *, void *) { return 0; }
void Camera_Start(int, void *) {}
void Camera_Stop(int, void *) {}
void Camera_CaptureFrame(int, u32 *, int, int, bool, void *) {}
void Mic_Start(void *) {}
void Mic_Stop(void *) {}
int Mic_ReadInput(s16 *, int, void *) { return 0; }
AACDecoder *AAC_Init() { return nullptr; }
void AAC_DeInit(AACDecoder *) {}
bool AAC_Configure(AACDecoder *, int, int) { return false; }
bool AAC_DecodeFrame(AACDecoder *, const void *, int, void *, int) { return false; }
bool Addon_KeyDown(KeyType, void *) { return false; }
void Addon_RumbleStart(u32, void *) {}
void Addon_RumbleStop(void *) {}
float Addon_MotionQuery(MotionQueryType, void *) { return 0.0f; }
DynamicLibrary *DynamicLibrary_Load(const char *) { return nullptr; }
void DynamicLibrary_Unload(DynamicLibrary *) {}
void *DynamicLibrary_LoadFunction(DynamicLibrary *, const char *) { return nullptr; }
} // namespace melonDS::Platform

static std::vector<u8> ReadAll(const char *path)
{
    std::ifstream f(path, std::ios::binary);
    return std::vector<u8>((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
}

// The DS's key bits as SetKeyMask takes them (a bit set: the key up).
static bool KeyBits(const std::string &keys, u32 &mask)
{
    static const char *names[] = {"A", "B", "SELECT", "START", "RIGHT", "LEFT", "UP", "DOWN", "R", "L", "X", "Y"};
    u32 down = 0;
    mask = 0xFFF;
    if (keys == "-")
        return true;
    if (keys.empty() || keys.back() == '+')
        return false;
    std::stringstream ss(keys);
    std::string k;
    while (std::getline(ss, k, '+'))
    {
        unsigned i = 0;
        while (i < 12 && k != names[i])
            ++i;
        if (i == 12)
            return false;
        down |= 1u << i;
    }
    mask &= ~down;
    return true;
}

static bool ParseFrame(const char *text, long &value)
{
    const char *end = text + std::strlen(text);
    const auto parsed = std::from_chars(text, end, value);
    return parsed.ec == std::errc{} && parsed.ptr == end && value >= 0;
}

static bool WriteNewFile(const char *path, const void *data, size_t size)
{
    FILE *file = std::fopen(path, "wbx");
    if (!file)
        return false;
    bool okay = std::fwrite(data, 1, size, file) == size;
    if (std::fclose(file) != 0)
        okay = false;
    if (!okay)
    {
        std::error_code error;
        std::filesystem::remove(path, error);
    }
    return okay;
}

int main(int argc, char **argv)
{
    if (argc != 5 && argc != 7 && argc != 8)
    {
        std::fprintf(stderr, "usage: melonref <rom.nds> <save.sav> <script> <out.raw> [first last] [YYYY-MM-DD-HH-MM]\n");
        return 2;
    }
    long first = 0, last = -1;
    if (argc >= 7 && (!ParseFrame(argv[5], first) || !ParseFrame(argv[6], last) || first > last))
    {
        std::fprintf(stderr, "invalid frame range\n");
        return 2;
    }
    namespace fs = std::filesystem;
    const char *load = std::getenv("MELONREF_LOAD");
    const char *checkpoint = std::getenv("MELONREF_SAVE");
    const char *saveImage = std::getenv("MELONREF_SAVE_IMAGE");
    const char *finalFrame = std::getenv("MELONREF_FINAL_FRAME");
    const char *gameClock = std::getenv("MELONREF_GAME_CLOCK");
    const char *menuTrace = std::getenv("MELONREF_MENU_TRACE");
    const char *captureGameFrom = std::getenv("MELONREF_CAPTURE_GAME_FROM");
    long captureInputFrom = 0;
    bool captureStarted = captureGameFrom == nullptr;
    if (captureGameFrom && (!ParseFrame(captureGameFrom, captureInputFrom) || first != 0 || last < 0))
    {
        std::fprintf(stderr, "MELONREF_CAPTURE_GAME_FROM requires a nonnegative game frame and range 0..COUNT-1\n");
        return 2;
    }
    const char *registerTrace = std::getenv("MELONREF_REGISTER_TRACE");
    const char *upperRegisterTrace = std::getenv("MELONREF_UPPER_REGISTER_TRACE");
    long upperRegisterTraceFrom = 0;
    if (upperRegisterTrace && !ParseFrame(upperRegisterTrace, upperRegisterTraceFrom)) return 2;
    long registerTraceCount = 100;
    const char *registerCount = std::getenv("MELONREF_REGISTER_COUNT");
    if (registerCount && (!ParseFrame(registerCount, registerTraceCount) || registerTraceCount < 1 || registerTraceCount > 10000))
        return 2;
    const char *displayTrace = std::getenv("MELONREF_DISPLAY_TRACE");
    long displayTraceFrom = 0;
    if (displayTrace && !ParseFrame(displayTrace, displayTraceFrom)) return 2;
    long registerTraceFrom = 0;
    if (registerTrace && !ParseFrame(registerTrace, registerTraceFrom)) return 2;
    long menuTraceFrom = 0;
    if (menuTrace && !ParseFrame(menuTrace, menuTraceFrom))
    {
        std::fprintf(stderr, "invalid MELONREF_MENU_TRACE game-frame start\n");
        return 2;
    }
    std::time_t gameClockBase = 0;
    if (gameClock && !ReplayClock_Parse(gameClock, &gameClockBase))
    {
        std::fprintf(stderr, "invalid MELONREF_GAME_CLOCK: expected YYYY-MM-DD-HH-MM\n");
        return 2;
    }
    const std::vector<const char *> outputs = {argv[4], checkpoint, saveImage, finalFrame};
    for (const char *output : outputs)
    {
        if (!output)
            continue;
        for (const char *input : {static_cast<const char *>(argv[1]), static_cast<const char *>(argv[2]),
                                  static_cast<const char *>(argv[3]), load})
        {
            std::error_code error;
            if (input && fs::equivalent(output, input, error))
            {
                std::fprintf(stderr, "output aliases an input: %s\n", output);
                return 2;
            }
        }
    }
    for (size_t i = 0; i < outputs.size(); i++)
    {
        if (!outputs[i])
            continue;
        for (size_t j = 0; j < i; j++)
        {
            std::error_code error;
            if (outputs[j] && (fs::absolute(outputs[i]).lexically_normal() ==
                              fs::absolute(outputs[j]).lexically_normal() ||
                              fs::equivalent(outputs[i], outputs[j], error)))
            {
                std::fprintf(stderr, "outputs need different paths\n");
                return 2;
            }
        }
    }
    std::error_code error;
    std::vector<u8> rom = ReadAll(argv[1]), save = ReadAll(argv[2]);
    if (rom.empty())
    {
        std::fprintf(stderr, "no ROM\n");
        return 1;
    }
    const bool exactInput = std::getenv("MELONREF_LEGACY_COUNTER") == nullptr;
    if (exactInput)
    {
        // Match the supported b2_us.sha1 before observing a pinned address.
        static const unsigned char expected[20] = {
            0xe5,0x1e,0x6d,0xfb,0x86,0x78,0xa3,0xd1,0x9d,0xcd,
            0x2a,0x10,0x69,0x1b,0x96,0xa5,0x69,0xca,0x0a,0xbb
        };
        unsigned char digest[20];
        SHA1_CTX hash;
        SHA1Init(&hash);
        if (rom.size() > UINT32_MAX) return 2;
        SHA1Update(&hash, rom.data(), (u32)rom.size());
        SHA1Final(digest, &hash);
        if (std::memcmp(digest, expected, sizeof(expected)) != 0)
        {
            std::fprintf(stderr, "exact input observer requires the supported clean Black 2 USA ROM (SHA-1 mismatch)\n");
            return 2;
        }
    }
    std::vector<std::pair<long, u32>> steps;
    {
        std::ifstream script(argv[3]);
        std::string line;
        size_t lineNumber = 0;
        while (std::getline(script, line))
        {
            ++lineNumber;
            const auto comment = line.find('#');
            if (comment != std::string::npos)
                line.resize(comment);
            if (line.find_first_not_of(" \t\r") == std::string::npos)
                continue;
            std::stringstream ss(line);
            long frames = 0;
            std::string keys = "-";
            std::string extra;
            u32 mask;
            if (!(ss >> frames >> keys) || frames <= 0 || !KeyBits(keys, mask) || ss >> extra)
            {
                std::fprintf(stderr, "invalid replay step at line %zu\n", lineNumber);
                return 2;
            }
            steps.push_back({frames, mask});
        }
        if (script.bad() || steps.empty())
        {
            std::fprintf(stderr, "no usable replay steps in %s\n", argv[3]);
            return 2;
        }
    }

    NDSCart::NDSCartArgs cartArgs;
    if (!save.empty())
    {
        cartArgs.SRAM = std::make_unique<u8[]>(save.size());
        std::memcpy(cartArgs.SRAM.get(), save.data(), save.size());
        cartArgs.SRAMLength = (u32)save.size();
    }
    auto cart = NDSCart::ParseROM(rom.data(), (u32)rom.size(), nullptr, std::move(cartArgs));
    if (!cart)
    {
        std::fprintf(stderr, "ROM not recognised\n");
        return 1;
    }
    NDSArgs args;
    args.JIT = std::nullopt;   // (the interpreter: the same frames every run)
    // (in zeroed memory: the GPU's constructor reads its VRAM capture flags before anything sets them, and with
    // garbage there it calls into a renderer it doesn't have yet)
    void *place = std::calloc(1, sizeof(NDS));
    if (!place)
    {
        std::fprintf(stderr, "could not allocate console state\n");
        return 1;
    }
    std::unique_ptr<NDS, void (*)(NDS *)> nds(new (place) NDS(std::move(args)), [](NDS *p) {
        p->~NDS();
        std::free(p);
    });
    nds->SetRenderer(std::make_unique<SoftRenderer>(*nds));
    nds->SetNDSCart(std::move(cart));
    nds->Reset();
    nds->SetupDirectBoot("game.nds");
    {
        int y, mo, d, h, mi;
        if (gameClock)
        {
            std::tm value = *std::localtime(&gameClockBase);
            nds->RTC.SetDateTime(value.tm_year + 1900, value.tm_mon + 1, value.tm_mday,
                                 value.tm_hour, value.tm_min, value.tm_sec);
        }
        else if (argc > 7 && std::sscanf(argv[7], "%d-%d-%d-%d-%d", &y, &mo, &d, &h, &mi) == 5)
            nds->RTC.SetDateTime(y, mo, d, h, mi, 0);
        else
        {
            std::time_t t = std::time(nullptr);
            std::tm lt = *std::localtime(&t);
            nds->RTC.SetDateTime(lt.tm_year + 1900, lt.tm_mon + 1, lt.tm_mday, lt.tm_hour, lt.tm_min, lt.tm_sec);
        }
    }
    nds->Start();
    // (MELONREF_LOAD: a savestate this tool wrote, to go on from; the script then counts from there)
    if (load)
    {
        std::vector<u8> st = ReadAll(load);
        Savestate state(st.data(), (u32)st.size(), false);
        if (st.empty() || !nds->DoSavestate(&state) || state.Error)
        {
            std::fprintf(stderr, "savestate %s not loaded\n", load);
            return 1;
        }
    }

    FILE *out = std::fopen(argv[4], "wb");
    if (!out)
        return 1;
    // The script is counted in the game's key reads, as the port's playback is (its NitroPort_GameFrameInput, once
    // a GFL_HIDUpdate): after each DS frame, how many the game made, from its SystemUI's frameCount (Black 2 US:
    // sSystemUI at 0x02141884, config/b2_us/arm9/symbols.txt; frameCount at +0x3E, include/gfl/input/input_ui.h).
    // Before the game's main loop has one, no key is held and the script waits. "frames" in the range below are
    // DS frames.
    const u32 uiPtrAddr = 0x02141884, frameCountOff = 0x3E;
    size_t stepAt = 0;
    long stepLeft = steps.empty() ? 0 : steps[0].first, gameFrames = 0;
    int lastCount = -1;
    long frame = 0;
    auto readU32 = [&](u32 addr) {
        u32 v;
        std::memcpy(&v, nds->MainRAM + (addr & nds->MainRAMMask), 4);
        return v;
    };
    const bool traceSteps = std::getenv("MELONREF_STEPS") != nullptr;
    size_t observedStep = (size_t)-1;
    bool writeFailed = false;
    long lastProgress = 0;
    bool stalled = false;
    u32 tracedMenu = 0;
    int tracedState = -1, tracedKeyMode = -1, tracedScroll = -32769;
    u32 tracedDisplay = ~0u, tracedBright = ~0u;
    struct VideoWrites { unsigned count = 0, first = 0, last = 0; } videoWrites[3];
    if (displayTrace)
        ARM9VideoWriteObserver = [&](u32 address, unsigned, unsigned line) {
            if (gameFrames < displayTraceFrom || gameFrames - displayTraceFrom >= 100) return;
            unsigned region = (address >> 24) == 7 ? 0 : (address & 0x00400000u) ? 2 : 1;
            auto &writes = videoWrites[region];
            if (!writes.count) writes.first = line;
            ++writes.count;
            writes.last = line;
        };
    auto traceHash = [](const u8 *data, unsigned length) {
        u32 hash = 2166136261u;
        while (length--) hash = (hash ^ *data++) * 16777619u;
        return hash;
    };
    if (displayTrace)
        ARM9DisplayWriteObserver = [&](u32 address, u32 value, unsigned width, unsigned line) {
            if (gameFrames >= displayTraceFrom && gameFrames - displayTraceFrom < 100)
                std::fprintf(stderr, "[display-write] game=%ld DS=%ld line=%u addr=%08x width=%u value=%08x\n",
                             gameFrames, frame, line, address, width, value);
        };
    if (exactInput)
    {
        // Black 2 US, pinned symbols: GFL_HIDUpdate (Thumb) at 0203d09c.
        if (rom.size() < 0x10 || std::memcmp(rom.data() + 0x0C, "IREO", 4) != 0)
        {
            std::fclose(out);
            std::fprintf(stderr, "exact input observer currently requires Black 2 USA\n");
            return 2;
        }
        ARM9ObservedAddress = 0x0203D09C;
        ARM9InstructionObserver = [&] {
            if (stepAt >= steps.size()) { nds->SetKeyMask(0xFFF); return; }
            ++gameFrames;
            if (displayTrace && gameFrames >= displayTraceFrom && gameFrames - displayTraceFrom < 100)
            {
                u8 bgcnt[8], scroll[16];
                // Scroll registers are write-only on the bus: observe the renderer's state.
                for (unsigned i = 0; i < 4; ++i) {
                    u16 bg = nds->GPU.GPU2D_B.BGCnt[i];
                    u16 x = nds->GPU.GPU2D_B.BGXPos[i], y = nds->GPU.GPU2D_B.BGYPos[i];
                    bgcnt[i * 2] = bg; bgcnt[i * 2 + 1] = bg >> 8;
                    scroll[i * 4] = x; scroll[i * 4 + 1] = x >> 8;
                    scroll[i * 4 + 2] = y; scroll[i * 4 + 3] = y >> 8;
                }
                std::fprintf(stderr, "[display-input] game=%ld DS=%ld line=%u oam=%08x palette=%08x bgcnt=%08x scroll=%08x\n",
                             gameFrames, frame, nds->GPU.VCount, traceHash(nds->GPU.OAM + 0x400, 0x400),
                             traceHash(nds->GPU.Palette + 0x400, 0x400), traceHash(bgcnt, sizeof(bgcnt)), traceHash(scroll, sizeof(scroll)));
            }
            if (upperRegisterTrace && gameFrames >= upperRegisterTraceFrom && gameFrames - upperRegisterTraceFrom < registerTraceCount)
                std::fprintf(stderr, "[upper-registers] game=%ld DS=%ld line=%u display=%08x bright=%04x\n",
                             gameFrames, frame, nds->GPU.VCount, nds->ARM9IORead32(0x04000000), nds->ARM9IORead16(0x0400006C));
            if (registerTrace && gameFrames >= registerTraceFrom && gameFrames - registerTraceFrom < registerTraceCount)
                std::fprintf(stderr, "[registers] game=%ld DS=%ld display=%08x bright=%04x\n",
                             gameFrames, frame, nds->ARM9IORead32(0x04001000), nds->ARM9IORead16(0x0400106C));
            lastProgress = frame;
            nds->SetKeyMask(steps[stepAt].second);
            if (gameClock)
            {
                std::time_t current = gameClockBase + gameFrames / 60;
                std::tm value = *std::localtime(&current);
                nds->RTC.SetDateTime(value.tm_year + 1900, value.tm_mon + 1, value.tm_mday,
                                     value.tm_hour, value.tm_min, value.tm_sec);
            }
            if (traceSteps && observedStep != stepAt)
                std::fprintf(stderr, "step %zu (keys %03x) at DS frame %ld, game frame %ld\n",
                             stepAt, (unsigned)(~steps[stepAt].second & 0xFFF), frame, gameFrames);
            observedStep = stepAt;
            if (--stepLeft == 0 && ++stepAt < steps.size()) stepLeft = steps[stepAt].first;
        };
        std::fprintf(stderr, "[input] observing actual GFL_HIDUpdate calls at 0203d09c\n");
    }
    else
        std::fprintf(stderr, "[input] legacy byte-counter inference; not an exact input-count gate\n");
    while (stepAt < steps.size())
    {
        if (!exactInput && gameClock)
        {
            std::time_t current = gameClockBase + gameFrames / 60;
            std::tm value = *std::localtime(&current);
            nds->RTC.SetDateTime(value.tm_year + 1900, value.tm_mon + 1, value.tm_mday,
                                 value.tm_hour, value.tm_min, value.tm_sec);
        }
        if (!exactInput) nds->SetKeyMask(lastCount < 0 ? 0xFFF : steps[stepAt].second);
        nds->RunFrame();
        u32 ui = readU32(uiPtrAddr);
        if (!exactInput && ui >= 0x02000000 && ui < 0x02400000)
        {
            int count = nds->MainRAM[(ui + frameCountOff) & nds->MainRAMMask];
            if (lastCount < 0 && load)
                lastCount = count;   // (going on from a savestate: the reads from here)
            int made = ReplayFrames_Advanced(lastCount, count);
            lastCount = count;
            for (; made > 0 && stepAt < steps.size(); made--)
            {
                gameFrames++;
                lastProgress = frame;
                if (--stepLeft == 0 && ++stepAt < steps.size())
                {
                    stepLeft = steps[stepAt].first;
                    if (traceSteps)
                        std::fprintf(stderr, "step %zu (keys %03x) from DS frame %ld, game frame %ld\n", stepAt,
                                     (unsigned)(~steps[stepAt].second & 0xFFF), frame + 1, gameFrames);
                }
            }
        }
        // Read-only inspection of the clean B2 FieldMenu layout. Identify
        // the live object by its currentItem self-pointer; never patch ROM
        // instructions or RAM to manufacture a matching input mode.
        if (menuTrace && gameFrames >= menuTraceFrom && ui >= 0x02000000 && ui < 0x02400000)
        {
            if (!tracedMenu)
            {
                for (u32 at = 0x02000000; at < 0x02400000 - 0x180; at += 4)
                {
                    if (readU32(at + 0xF8) == at + 0x34 && readU32(at + 0x0C) <= 14 &&
                        readU32(at + 0x2C) <= 1 && readU32(at + 0x04) >= 0x02000000 &&
                        readU32(at + 0x04) < 0x02400000)
                    {
                        tracedMenu = at;
                        break;
                    }
                }
            }
            if (tracedMenu)
            {
                int state = (int)readU32(tracedMenu + 0x0C), keyMode = (int)readU32(tracedMenu + 0x2C);
                int scroll = (short)nds->ARM9Read16(tracedMenu + 0xFC);
                u32 display = nds->ARM9IORead32(0x04001000);
                u32 bright = nds->ARM9IORead16(0x0400106C);
                if (state != tracedState || keyMode != tracedKeyMode || scroll != tracedScroll ||
                    display != tracedDisplay || bright != tracedBright)
                {
                    std::fprintf(stderr, "[menu] DS=%ld game=%ld ptr=%08x state=%d keyMode=%d touch=%u rate=%u count=%u scroll=%d display=%08x bright=%04x\n",
                                 frame, gameFrames, tracedMenu, state, keyMode,
                                 nds->MainRAM[(ui + 0x3C) & nds->MainRAMMask],
                                 nds->MainRAM[(ui + 0x3D) & nds->MainRAMMask],
                                 nds->MainRAM[(ui + 0x3E) & nds->MainRAMMask], scroll, display, bright);
                    tracedScroll = scroll;
                    tracedDisplay = display;
                    tracedBright = bright;
                    tracedState = state;
                    tracedKeyMode = keyMode;
                }
                if (state < 0 || state > 14 || keyMode < 0 || keyMode > 1)
                    menuTrace = nullptr;
            }
        }
        if (displayTrace) {
            static const char *regions[] = {"OAM-B", "BG-B", "OBJ-B"};
            for (unsigned i = 0; i < 3; ++i) {
                auto &writes = videoWrites[i];
                if (writes.count)
                    std::fprintf(stderr, "[video-writes] game=%ld DS=%ld region=%s count=%u first_line=%u last_line=%u\n",
                                 gameFrames, frame, regions[i], writes.count, writes.first, writes.last);
                writes = {};
            }
        }
        if (!captureStarted && gameFrames >= captureInputFrom)
        {
            last += frame;
            first = frame;
            captureStarted = true;
            std::fprintf(stderr, "[capture] first DS frame %ld after game input frame %ld\n", frame, gameFrames);
        }
        if (captureStarted && frame >= first && (last < 0 || frame <= last))
        {
            void *top = nullptr, *bottom = nullptr;
            if (nds->GPU.GetFramebuffers(&top, &bottom))
            {
                if (std::fwrite(top, 4, 256 * 192, out) != 256 * 192 ||
                    std::fwrite(bottom, 4, 256 * 192, out) != 256 * 192)
                {
                    writeFailed = true;
                    break;
                }
            }
        }
        if (frame - lastProgress >= 3600)
        {
            std::fprintf(stderr, "no game-frame progress for 3600 DS frames (step %zu)\n", stepAt + 1);
            stalled = true;
            break;
        }
        frame++;
    }
    ARM9VideoWriteObserver = nullptr;
    ARM9DisplayWriteObserver = nullptr;
    ARM9InstructionObserver = nullptr;
    ARM9ObservedAddress = ~0u;
    if (std::fclose(out) != 0 || writeFailed)
    {
        std::fprintf(stderr, "could not finish writing frame dump\n");
        return 1;
    }
    if (stalled)
        return 1;
    if (finalFrame)
    {
        void *top = nullptr, *bottom = nullptr;
        if (!nds->GPU.GetFramebuffers(&top, &bottom))
            return 1;
        std::vector<u8> pixels(256 * 384 * 4);
        std::memcpy(pixels.data(), top, 256 * 192 * 4);
        std::memcpy(pixels.data() + 256 * 192 * 4, bottom, 256 * 192 * 4);
        if (!WriteNewFile(finalFrame, pixels.data(), pixels.size()))
        {
            std::fprintf(stderr, "final frame export failed: %s\n", finalFrame);
            return 1;
        }
    }
    if (saveImage && !WriteNewFile(saveImage, nds->GetNDSSave(), nds->GetNDSSaveLength()))
    {
        std::fprintf(stderr, "save image export failed: %s\n", saveImage);
        return 1;
    }
    // (MELONREF_SAVE: a savestate at the script's end, for MELONREF_LOAD)
    if (checkpoint)
    {
        if (fs::equivalent(checkpoint, argv[4], error))
        {
            std::fprintf(stderr, "checkpoint aliases the frame dump\n");
            return 2;
        }
        Savestate state;
        nds->DoSavestate(&state);
        FILE *f = std::fopen(checkpoint, "wb");
        bool saved = !state.Error && f && std::fwrite(state.Buffer(), state.Length(), 1, f) == 1;
        if (f && std::fclose(f) != 0)
            saved = false;
        if (!saved)
        {
            std::fprintf(stderr, "savestate %s not written\n", checkpoint);
            return 1;
        }
    }
    std::fprintf(stderr, "%ld DS frames run, %ld game frames\n", frame, gameFrames);
    return 0;
}
