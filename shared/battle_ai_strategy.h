#ifndef BOUNDLESS_BATTLE_AI_STRATEGY_H
#define BOUNDLESS_BATTLE_AI_STRATEGY_H
#include "battle_ai_policy.h"

static inline int bai_lowers_accuracy_only(unsigned move) {
    return move == 28 || move == 108 || move == 134 || move == 148; /* Sand Attack, Smokescreen, Kinesis, Flash */
}

/* Native stall bonuses can still offset a second drop. Stages are centred on 6. */
static inline int bai_accuracy_drop_score(unsigned stage) {
    if (stage >= 6) return 0;
    if (stage == 5) return -2;
    return stage ? -5 : -20;
}

/* Bit positions match native stage IDs (Atk, Def, SpA, SpD, Spe). */
static inline unsigned bai_setup_mask(unsigned move) {
    switch (move) {
    case 14: case 187: case 336: case 468: return 2; /* Swords Dance, Belly Drum, Howl, Hone Claws */
    case 151: case 334: case 538: return 4; /* Acid Armor, Iron Defense, Cotton Guard */
    case 417: case 294: return 8; /* Nasty Plot, Tail Glow */
    case 133: case 268: return 16; /* Amnesia, Charge */
    case 97: case 397: case 475: return 32; /* Agility, Rock Polish, Autotomize */
    case 339: case 489: return 6; /* Bulk Up, Coil */
    case 347: return 24; /* Calm Mind */
    case 322: case 455: return 20; /* Cosmic Power, Defend Order */
    case 349: case 508: case 882: return 34; /* Dragon Dance, Shift Gear, Tidy Up */
    case 837: return 38; /* Victory Dance */
    case 483: return 56; /* Quiver Dance */
    case 504: case 868: return 42; /* Shell Smash, Fillet Away */
    case 748: case 775: return 62; /* No Retreat, Clangorous Soul */
    case 74: case 526: return 10; /* Growth, Work Up */
    default: return 0;
    }
}

/* Pure decisions. Only projected damage is changed, never live battle state. */
static inline int bai_survival_damage(int hp, int max, int damage, unsigned item,
                                      unsigned ability, int breaker, unsigned hits) {
    if (hp > 0 && hp == max && damage >= hp && hits <= 1 &&
        (item == 275 || (ability == 5 && !breaker))) return hp - 1;
    return damage;
}

static inline int bai_stage_after(int stage, int delta, unsigned ability) {
    if (ability == 86) delta *= 2; /* Simple */
    if (ability == 126) delta = -delta; /* Contrary */
    int result = stage + delta;
    return result < 0 ? 0 : result > 12 ? 12 : result;
}

/* Native stages are centred on 6. Fixed-point ratios avoid a division
 * runtime on ARM9. Round only the final result. */
#if defined(__arm__) && !defined(SDK_PORT_3DS)
__attribute__((section(".ai_vm")))
#endif
static inline int bai_stage_scale(int value, int from, int to) {
    static const unsigned short ratio[] = {64,73,85,102,128,171,256,384,512,640,768,896,1024};
    if (from == to || (unsigned)from > 12 || (unsigned)to > 12) return value;
    unsigned scale = (ratio[to] * ratio[12-from] + 16u) >> 5;
    return (int)(((unsigned)value * scale + 1024u) >> 11);
}

typedef struct {
    unsigned known, recent;
} BaiDefenseTargets;

static inline int bai_record_defense(BaiDefenseTargets *targets, unsigned move, unsigned category, unsigned last) {
    /* Psyshock, Psystrike and Secret Sword target Defense. */
    int special = category == 2 && move != 473 && move != 540 && move != 548;
    unsigned defense = special ? 16u : 4u;
    targets->known |= defense;
    if (move == last) targets->recent = defense;
    return special;
}

static inline int bai_setup_relevant(unsigned gains, unsigned defenses) {
    /* With no known damage, keep both defenses in consideration. */
    return !defenses || (gains & ~(4u | 16u)) || (gains & defenses);
}

static inline int bai_defense_delta(unsigned move, int special, unsigned ability, unsigned item) {
    switch (move) {
    case 504: /* Shell Smash */
        return ability == 126 ? -1 : (item == 214 ? 0 : -1); /* Contrary, White Herb */
    case 339: case 489: case 837: return !special; /* Bulk Up, Coil, Victory Dance */
    case 268: /* Charge */
    case 347: case 483: return special; /* Calm Mind, Quiver Dance */
    case 334: case 151: return special ? 0 : 2; /* Iron Defense, Acid Armor */
    case 538: return special ? 0 : 3; /* Cotton Guard */
    case 133: return special ? 2 : 0; /* Amnesia */
    case 322: case 455: case 748: case 775: return 1; /* Cosmic Power, Defend Order, No Retreat, Clangorous Soul */
    default: return 0;
    }
}

/* Maximum legal pair, keeping distinct damage before and after setup.
 * 'alone' caps a lone hit against an intact Sash. A second hit after damage
 * can finish the target even when that same hit alone could not. */
static inline void bai_project_pair(int hits[3], int now, int next, int alone, unsigned pp) {
    if (!pp) return;
    int best = now > alone ? now : alone;
    if (hits[0] && hits[0] + next > best) best = hits[0] + next;
    if (now && now + hits[1] > best) best = now + hits[1];
    if (pp > 1 && now && now + next > best) best = now + next;
    if (best > hits[2]) hits[2] = best;
    if (now > hits[0]) hits[0] = now;
    if (next > hits[1]) hits[1] = next;
}

/* Recovery must survive the hit before it can matter. 'residual' is
 * signed net end-of-turn loss, 'foe_tick' rewards winning a poison race. */
static inline int bai_recovery_score_amt(int hp, int max, int heal, int before, int after,
                                         int residual, int foe_tick) {
    if (hp >= max || before >= hp) return -20;
    int healed = hp - before + heal;
    if (healed > max) healed = max;
    int left = healed - after - residual;
    if (left <= 0) return -20;
    if (hp <= before + after + residual) return 5;
    if (left <= hp && !foe_tick) return -4;
    if (foe_tick || hp * 2 <= max) return 3;
    return hp * 4 > max * 3 ? -3 : 0;
}

static inline int bai_recovery_score(int hp, int max, int before, int after,
                                     int residual, int foe_tick) {
    return bai_recovery_score_amt(hp, max, max >> 1, before, after, residual, foe_tick);
}

/* Partner benefit requires an active ability, a useful effect and a hit
 * that cannot hurt that ally. A dangerous ally hit wins over bonuses. */
static inline int bai_partner_score(int damage, int hp, int benefit, int protected) {
    if (protected) return 0;
    if (damage >= hp && damage > 0) return -20;
    if (damage > 0) return damage * 4 >= hp ? -8 : -3;
    return benefit ? 3 : 0;
}

static inline int bai_pivot_score(int live, int safe, int boosted, int regen, int loop, int ko) {
    if (ko) return 0;
    if (!live) return -8;
    if (loop) return -6;
    if (boosted && !regen) return -3;
    return safe ? (regen ? 5 : 2) : -2;
}

static inline int bai_hazard_score(int reserves, int full, int reflected, int absorber) {
    if (!reserves || full || reflected) return -20;
    return absorber ? -3 : 0;
}

#endif
