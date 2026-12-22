#ifndef BOUNDLESS_DIFFICULTY_PICKER_H
#define BOUNDLESS_DIFFICULTY_PICKER_H

#include <stdint.h>

#define BB2_DIFFICULTY_EASY      0u
#define BB2_DIFFICULTY_NORMAL    1u
#define BB2_DIFFICULTY_CHALLENGE 2u
#define BB2_DIFFICULTY_COUNT     3u

#define BB2_DIFFICULTY_PICKER_TITLE  "Choose a difficulty."
#define BB2_DIFFICULTY_PICKER_FOOTER "Up/Down: Choose   A: Start   B: Back"

/* Symmetric 28x20 tile window inside the 32x24 frame (16px left & right margins). */
#define BB2_DIFFICULTY_PICKER_WIN_X    2u
#define BB2_DIFFICULTY_PICKER_WIN_Y    2u
#define BB2_DIFFICULTY_PICKER_WIN_W    28u
#define BB2_DIFFICULTY_PICKER_WIN_H    20u
#define BB2_DIFFICULTY_PICKER_FOOTER_X 15u

static const char *const kBb2DifficultyNames[BB2_DIFFICULTY_COUNT] = {
    "Easy",
    "Normal",
    "Challenge",
};

static const char *const kBb2DifficultyNotes[BB2_DIFFICULTY_COUNT] = {
    "No level caps. Battle items allowed.",
    "Level caps, Set mode, no battle items.",
    "Normal rules with stronger trainers.",
};

static inline uint8_t bb2_difficulty_picker_step(uint8_t cur, int dir)
{
    if (cur >= BB2_DIFFICULTY_COUNT) {
        cur = BB2_DIFFICULTY_NORMAL;
    }
    return (uint8_t)((cur + (dir < 0 ? 2u : 1u)) % BB2_DIFFICULTY_COUNT);
}

/* Default BW1 hero name ("Hilbert") when Memory Link is always-on without a linked BW1 save. */
static const uint16_t kBb2DefaultMemoryLinkName[8] = {
    'H', 'i', 'l', 'b', 'e', 'r', 't', 0xFFFFu
};

#define BB2_DEFAULT_MEMORY_LINK_GENDER 0u /* GENDER_MALE */

#endif /* BOUNDLESS_DIFFICULTY_PICKER_H */
