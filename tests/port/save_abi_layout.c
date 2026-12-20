/* Host V7 save-layout oracle: DS 4-byte u64/s64 ABI vs GCC's default 8-byte align. */
#include <stddef.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int32_t s32;
typedef int BOOL;

#if defined(SAVE_ABI_DS)
typedef unsigned long long u64 __attribute__((aligned(4)));
typedef signed long long s64 __attribute__((aligned(4)));
#else
typedef unsigned long long u64;
typedef signed long long s64;
#endif

typedef struct {
    u8 year;
    u8 month;
    u8 day;
    u8 padding3;
} TimeSigBadgeDate;

typedef struct {
    u32 signature[0x180];
    u16 personality;
    u8 unionViewChanged;
    u8 signBlinks;
    TimeSigBadgeDate badgeDates[8];
    union {
        s64 seconds;
        struct {
            u32 secondsLow;
            u32 secondsHigh;
        };
    };
    u8 padding62C[0xc];
    u16 badgePolish[8];
    u8 padding648[0x10];
} TimeSigSave;

typedef struct {
    u8 selection[6];
    u8 probability[6];
    u16 level1;
    u16 level2;
} PassPowerLevel;

typedef struct {
    PassPowerLevel levels;
    u8 padding10[0x190];
    u8 powers[3];
    u8 padding1A3;
    u8 specialFlags[2];
    u8 padding1A6[6];
    u64 seconds;
} HighLinkSave;

typedef enum { RTC_WEEK_SUNDAY = 0 } RTCWeek;
typedef struct {
    u32 year;
    u32 month;
    u32 day;
    RTCWeek week;
} RTCDate;
typedef struct {
    u32 hour;
    u32 minute;
    u32 second;
} RTCTime;

typedef struct {
    u32 valid;
    RTCDate date;
    RTCTime time;
    s32 day;
    s64 startSeconds;
    s64 seconds;
    u32 dayMinutes;
} AdventureTime;

typedef struct {
    s64 rtcOffset;
    u8 ownerMac[6];
    u8 birthdayMonth;
    u8 birthdayDay;
    AdventureTime time;
    u8 padding48[0x14];
} AdventureSave;

typedef struct {
    u32 cash;
    u32 badges;
    u16 faveSpecies;
    u8 faveForm : 6;
    u8 faveIsEgg : 1;
    u8 faveIsFemale : 1;
    u8 keyNotice;
    u8 keyboardTypes[12];
    u32 paletteParkHighScore : 28;
    u32 paletteParkResult : 4;
    u32 thankedCount;
    u32 passerbyCount;
    u16 greeting[9];
    u16 thanks[9];
    u8 surveyRank;
    u8 startMenuFlags;
    u8 surveyQuestion;
    u8 surveyAnswers[3];
    u16 surveyCounts[3];
    s64 surveySeconds;
    u16 gymParties[8][6];
    u32 drTable[8];
    u8 paddingdc[4];
    u32 battleRecorderColor;
    u16 hallOfFameMinutes;
    u8 paddinge6[0xa];
} TrainerGameInfoSave;

static void expect(int ok, const char *label, size_t got, size_t want)
{
    if (!ok) {
        fprintf(stderr, "%s: got %#zx want %#zx\n", label, got, want);
        exit(1);
    }
}

int main(void)
{
#if defined(SAVE_ABI_DS)
    expect(offsetof(TimeSigSave, seconds) == 0x624, "TimeSigSave.seconds",
           offsetof(TimeSigSave, seconds), 0x624);
    expect(sizeof(TimeSigSave) == 0x658, "TimeSigSave", sizeof(TimeSigSave), 0x658);
    expect(offsetof(HighLinkSave, seconds) == 0x1ac, "HighLinkSave.seconds",
           offsetof(HighLinkSave, seconds), 0x1ac);
    expect(sizeof(HighLinkSave) == 0x1b4, "HighLinkSave", sizeof(HighLinkSave), 0x1b4);
    expect(offsetof(AdventureSave, time.startSeconds) == 0x34, "AdventureTime.startSeconds",
           offsetof(AdventureSave, time.startSeconds), 0x34);
    expect(sizeof(AdventureSave) == 0x5c, "AdventureSave", sizeof(AdventureSave), 0x5c);
    expect(offsetof(TrainerGameInfoSave, surveySeconds) == 0x54, "TrainerGameInfoSave.surveySeconds",
           offsetof(TrainerGameInfoSave, surveySeconds), 0x54);
    expect(sizeof(TrainerGameInfoSave) == 0xf0, "TrainerGameInfoSave", sizeof(TrainerGameInfoSave), 0xf0);
    printf("ds-abi timesig.seconds=%#zx size=%#zx highlink.seconds=%#zx\n",
           (size_t)offsetof(TimeSigSave, seconds), sizeof(TimeSigSave),
           (size_t)offsetof(HighLinkSave, seconds));
#else
    expect(offsetof(TimeSigSave, seconds) == 0x628, "broken TimeSigSave.seconds",
           offsetof(TimeSigSave, seconds), 0x628);
    expect(sizeof(TimeSigSave) == 0x660, "broken TimeSigSave", sizeof(TimeSigSave), 0x660);
    expect(offsetof(HighLinkSave, seconds) == 0x1b0, "broken HighLinkSave.seconds",
           offsetof(HighLinkSave, seconds), 0x1b0);
    expect(sizeof(HighLinkSave) == 0x1b8, "broken HighLinkSave", sizeof(HighLinkSave), 0x1b8);
    printf("gcc-default timesig.seconds=%#zx size=%#zx (incompatible)\n",
           (size_t)offsetof(TimeSigSave, seconds), sizeof(TimeSigSave));
#endif
    return 0;
}
