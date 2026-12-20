#ifndef POKEBW_REPLAY_FRAMES_H
#define POKEBW_REPLAY_FRAMES_H

/* GFL's byte counter wraps naturally and is explicitly reset by field
 * updates. A backwards reset to zero is an update, not a stalled frame.
 * Observe once per DS frame; an unchanged counter means no observed update. */
static inline int ReplayFrames_Advanced(int previous, int current)
{
    int delta;
    if (previous < 0) return current <= 4 ? current : 1;
    delta = (current - previous) & 255;
    if (delta <= 4) return delta;
    return current > 0 && current <= 4 ? current : 1;
}

#endif
