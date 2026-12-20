#ifndef POKEBW_REPLAY_CLOCK_H
#define POKEBW_REPLAY_CLOCK_H

#include <string.h>
#include <time.h>

/* A civil local time on each platform, exactly YYYY-MM-DD-HH-MM. Both
 * harnesses advance it by one second per 60 scripted game frames. This
 * controls a test input; normal game builds continue using the real RTC. */
static inline int ReplayClock_Parse(const char *text, time_t *base)
{
    struct tm value;
    int fields[5] = {0}, i, part = 0;
    if (text == NULL || base == NULL || strlen(text) != 16) return 0;
    for (i = 0; i < 16; i++) {
        if (i == 4 || i == 7 || i == 10 || i == 13) {
            if (text[i] != '-') return 0;
            part++;
        } else {
            if (text[i] < '0' || text[i] > '9') return 0;
            fields[part] = fields[part] * 10 + text[i] - '0';
        }
    }
    if (fields[0] < 2000 || fields[0] > 2099 || fields[1] < 1 || fields[1] > 12 ||
        fields[2] < 1 || fields[2] > 31 || fields[3] > 23 || fields[4] > 59) return 0;
    memset(&value, 0, sizeof(value));
    value.tm_year = fields[0] - 1900;
    value.tm_mon = fields[1] - 1;
    value.tm_mday = fields[2];
    value.tm_hour = fields[3];
    value.tm_min = fields[4];
    value.tm_isdst = -1;
    *base = mktime(&value);
    return *base != (time_t)-1 && value.tm_year == fields[0] - 1900 &&
           value.tm_mon == fields[1] - 1 && value.tm_mday == fields[2] &&
           value.tm_hour == fields[3] && value.tm_min == fields[4];
}

#endif
