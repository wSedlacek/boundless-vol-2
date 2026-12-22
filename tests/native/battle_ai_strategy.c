/* Host fixtures for the actual trainer-VM helpers. No NDS addresses are
 * callable here. Damage and speed are controlled inputs, never live commands. */
#include <assert.h>
#include <stdint.h>
#include "battle_ai_strategy.h"

typedef struct {
    unsigned id, hp, max, ability, item, stage, accuracy, speed, move, pp, last, type;
    int damage, status, blocked, inactive;
    unsigned coverage;
} Mon;
static Mon fixture_mons[6];
static int foes, allies, reserves, mode, turn, disabled, fixture_room, decision;
static unsigned fixture_terrain;
static unsigned layer[9];
static unsigned expand(unsigned code, uint8_t* out) {
    if ((code >> 8) == 4) { out[0] = 3; return allies; }
    out[0] = 0; out[1] = 2;
    return foes;
}
static unsigned stat(Mon* m, unsigned i) {
    if (i == 6) return m->accuracy;
    if (i == 13) return m->hp;
    if (i == 14) return m->max;
    if (i == 17) return m->ability;
    return m->stage;
}
#define M(m) ((Mon*)(m))
#define B2_GetBattleMonStat(m,i) stat(m,i)
#define B2_GetMonID(m) M(m)->id
#define B2_GetMonPos(sf,id) (id)
#define B2_GetBattleMon(sf,id) (&fixture_mons[id])
#define B2_GetBattleMonMoveCount(m) (M(m)->coverage ? 2u : 1u)
#define B2_GetMovePP(m,i) M(m)->pp
#define B2_GetPreviousMoveUsed(m) M(m)->last
#define B2_MoveGetID(m,i) ((i) ? M(m)->coverage : M(m)->move)
#define B2_PML_MoveIsDamaging(m) (!bai_setup_mask(m) && (m)!=114 && (m)!=182)
#define B2_PML_MoveGetParam(m,i) ((i)==27 ? ((m)==435 ? 4 : 0) : (i)==4 ? 100 : \
    (i)==8 ? ((m)==24 ? 2 : 0) : (i)==2 ? ((m)==55 || (m)==473 ? 2 : 1) : 0)
#define B2_DoesMonHaveType(m,t) (M(m)->type==(t))
#define B2_GetPokeType(m) (M(m)->type*257)
#define B2_PokeTypePair_GetType1(p) ((p)>>8)
#define B2_PokeTypePair_GetType2(p) ((p)&255)
#define B2_PokeTypePair_IsMonotype(p) 1
#define B2_PML_MoveGetType(m) ((m)==89 ? TYPE_GROUND : TYPE_NORMAL)
#define B2_GetTypeEffectiveness(t,d) ((t)==TYPE_GROUND && (d)==TYPE_FLYING ? 0 : 3)
#define B2_GetTypeEffectivenessMult(a,b) (a)
#define B2_GetBattleMonStatus(m) M(m)->status
#define B2_GetBattleMonHeldItem(m) M(m)->item
#define B2_CanUseItem(sf,id) (!disabled)
#define B2_CheckCondition(m,c) 0
#define B2_MovePriority(sf,m,a) ((m)==420 ? 8 : 7)
#define B2_CalculateSpeed(sf,m,f) ((int)M(m)->speed)
#define B2_OutOfRange(sf,a,b,m) fixture_mons[a].blocked
#define B2_ServerEvent_GetWeather(sf) 0
#define B2_AL4_GetTerrain() fixture_terrain
#define B2_GetSideFromMonID(id) ((id)&1)
#define B2_CheckSideCondition(sf,s,i) layer[i]
#define B2_GetSideConditionCount(sf,s,i) layer[i]
#define B2_GetMoveTypeEff(sf,a,b,m) (foes>0)
#define B2_Turn(sf) turn
#define B2_ExpandOpponents(sf,pos,ids) expand(pos,ids)
#define B2_MonParty(sf,id) ((void*)fixture_mons)
#define B2_AllyParty(sf,id) ((void*)0)
#define B2_PartySize(p) ((unsigned)reserves)
#define B2_GetBattleMonFromParty(p,i) (&fixture_mons[4+i])
#define B2_CanPokemonBattle(m) (M(m)->hp>0)
#define B2_IsActive(sf,id) (!fixture_mons[id].inactive)
#define B2_VM_Read32(vm) 0
#define B2_AIConditionalJump(vm,op,hp,dmg,off) (decision=((hp)<=(dmg)))
#define Hook_AI_CalcDamage(sf,a,b,m,eff,roll) ((eff) && (m)==89 && fixture_mons[b].type==2 ? 0 : (m)==85 ? 150 : fixture_mons[a].damage)
#define bb2_get_difficulty_mode() mode
#define bai_gravity() 0
#define room_after_setup(m) fixture_room
#define incoming_effectiveness(sf,foe,fixture_mons,pair,item,g) 2
#define AI_VM
/* INSERT_RUNTIME */

static void reset(void) {
    ai_reset_revealed_moves();
    for (unsigned i=0; i<6; ++i)
        fixture_mons[i]=(Mon){.id=i,.hp=100,.max=100,.stage=6,.accuracy=6,.speed=100,.move=33,.pp=5,.damage=40,.inactive=i>=4};
    for (int i=0; i<9; ++i) layer[i]=0;
    foes=1; allies=0; turn=1; reserves=1; mode=BAI_DIFF_CHALLENGE; disabled=fixture_room=0;
    fixture_terrain=0;
}

static int danger(unsigned move) {
    return setup_danger(fixture_mons, &fixture_mons[1], move, bai_setup_mask(move));
}
static int score(unsigned move) {
    int initial[4]={100};
    return strategy_score(fixture_mons,&fixture_mons[1],&fixture_mons[0],move,initial);
}

int main(void) {
    reset();
    /* AI-01/02. Hidden off-type damage must not affect Easy or Normal.
     * Only the previous move can reveal it. Exhaustion always wins. */
    fixture_mons[0].type=10; fixture_mons[0].damage=140;
    for (mode=BAI_DIFF_EASY; mode<=BAI_DIFF_NORMAL; ++mode) assert(!danger(349));
    mode=BAI_DIFF_CHALLENGE; assert(danger(349));
    mode=BAI_DIFF_EASY; fixture_mons[0].last=33; assert(danger(349));
    fixture_mons[0].pp=0; assert(!danger(349));
    reset();
    /* AI-03/04. A single hit, a priority follow-up, multi-hit, chip,
     * suppression, a broken Sash and Mold Breaker versus Sturdy. */
    fixture_mons[0].damage=150; fixture_mons[1].item=275;
    assert(!danger(349));
    fixture_mons[0].move=420; assert(danger(349));
    fixture_mons[0].pp=1; assert(!danger(349));
    fixture_mons[0].move=24; assert(danger(349));
    fixture_mons[0].move=33; fixture_mons[1].status=4; assert(danger(349));
    fixture_mons[1].status=0; disabled=1; assert(danger(349));
    disabled=0; fixture_mons[1].hp=99; assert(danger(349));
    fixture_mons[1].hp=100; fixture_mons[1].item=0; fixture_mons[1].ability=5; assert(!danger(349));
    fixture_mons[0].ability=104; assert(danger(349));
    fixture_mons[1].item=275; assert(!danger(349));
    reset();
    /* AI-05/06. Reflected or irrelevant hazards, toxic absorption, spin,
     * lethal entry, boots and a wounded pivot with Regenerator. */
    assert(hazardous_side(fixture_mons,&fixture_mons[1],6,0)==0);
    fixture_mons[0].ability=156; assert(hazardous_side(fixture_mons,&fixture_mons[1],6,0)<0);
    fixture_mons[1].ability=104; assert(hazardous_side(fixture_mons,&fixture_mons[1],6,0)==0);
    reserves=0; assert(hazardous_side(fixture_mons,&fixture_mons[1],6,0)<0);
    reserves=1; layer[7]=1; assert(score(229)>0);
    fixture_mons[4].type=TYPE_POISON; assert(score(229)==0);
    layer[6]=3; fixture_mons[4].hp=25; assert(score(229)>0 && score(369)<0);
    fixture_mons[4].item=814; layer[7]=0; assert(score(229)==0 && score(369)>0);
    fixture_mons[1].stage=8; assert(score(369)<0);
    fixture_mons[1].damage=120; assert(score(369)==0);
    fixture_mons[1].damage=40; fixture_mons[1].ability=144; fixture_mons[1].hp=40; assert(score(369)>0);
    fixture_mons[1].move=85; assert(score(369)<0);
    fixture_mons[0].item=275; assert(score(369)>0);
    fixture_mons[0].item=0; fixture_mons[1].pp=0; assert(score(369)>0);
    reset();
    /* AI-07. Order matters for recovery and Roost changes typing only
     * when the user moves first. */
    assert(score(105)<0);
    fixture_mons[1].hp=35; fixture_mons[0].speed=150; assert(score(105)<0);
    fixture_mons[0].speed=80; assert(score(105)>0);
    fixture_mons[1].type=TYPE_FLYING; fixture_mons[0].move=89; fixture_mons[0].damage=100;
    assert(score(355)<0 && score(105)>0);
    fixture_mons[0].move=33; fixture_mons[0].damage=55; fixture_mons[1].hp=70;
    assert(score(105)<0); fixture_mons[0].status=5; assert(score(105)>0);
    reset();
    /* Accuracy drops follow the target, even across different moves. */
    fixture_mons[1].last=28;
    assert(score(28)==0);
    fixture_mons[0].accuracy=5;
    assert(score(28)==-2 && score(108)==-2);
    fixture_mons[0].accuracy=4;
    assert(score(28)==-5 && score(134)==-5 && score(148)==-5);
    assert(score(189)==0); /* Mud-Slap still deals damage. */
    fixture_mons[0].accuracy=0;
    assert(score(28)==-20);
    reset();
    /* AI-08/09. Setup must achieve something and respect known counters. */
    fixture_mons[1].stage=12; assert(score(14)<0);
    fixture_mons[1].stage=6; fixture_mons[1].ability=126; assert(score(14)<0);
    fixture_mons[1].ability=86; assert(setup_speed(fixture_mons,&fixture_mons[1],349,100)==200);
    fixture_mons[1].ability=0; fixture_mons[0].ability=109; assert(score(14)<0);
    fixture_mons[1].ability=104; assert(score(14)==0);
    fixture_mons[0].ability=0; fixture_mons[0].move=114; assert(score(14)<0);
    mode=BAI_DIFF_EASY; assert(score(14)==0);
    fixture_mons[0].last=114; assert(score(14)<0);
    fixture_mons[0].last=0; fixture_mons[0].move=33; fixture_mons[1].damage=100; assert(score(14)<0);
    mode=BAI_DIFF_CHALLENGE; fixture_mons[1].damage=40; fixture_mons[0].speed=80; fixture_mons[0].damage=80;
    assert(danger(504)); fixture_mons[1].item=214; assert(!danger(504));
    fixture_mons[0].damage=120; assert(!danger(334));
    reset();
    /* Repeated Tackle outweighs known Water Gun coverage. */
    fixture_mons[0].coverage=55;
    assert(score(133)==0);
    fixture_mons[0].last=33;
    for (turn=2; turn<=4; ++turn) {
        assert(score(268)<0 && score(133)<0);
        assert(score(334)==0 && score(322)==0);
    }
    assert(score(347)==0); /* Calm Mind still raises Special Attack. */
    fixture_mons[0].coverage=0;
    fixture_mons[0].last=fixture_mons[0].move=473;
    assert(score(133)<0 && score(334)==0);
    fixture_mons[0].last=fixture_mons[0].move=55;
    assert(score(133)==0 && score(268)==0 && score(334)<0);
    foes=2; fixture_mons[2].damage=5;
    assert(score(133)==0 && score(334)==0);
    reset();
    /* AI-10. A repeated query is not a switch. Progress breaks a loop. */
    assert(!bai_predicted_types(1, 1, 0, 0, 2, 0));
    assert(!bai_predicted_types(1, 2, 2, 4, 2, 0));
    assert(!bai_predicted_types(1, 2, 2, 4, 2, 0));
    assert(bai_predicted_types(1, 3, 0, 0, 2, 0) == 5);
    assert(!bai_predicted_types(1, 3, 0, 0, 1, 0));
    assert(!bai_predicted_types(1, 4, 2, 4, 1, 0));
    assert(bai_predicted_types(1, 5, 0, 0, 1, 0) == 5);
    assert(!bai_predicted_types(1, 5, 0, 0, 0, 0));
    assert(bai_predicted_types(1, 6, 0, 0, 1, 0) == 5);
    assert(bai_predicted_types(1, 7, 0, 0, 1, 0) == 5);
    assert(!bai_predicted_types(1, 8, 0, 0, 1, 0));
    assert(!bai_predicted_types(1, 9, 2, 4, 2, 0));
    assert(!bai_predicted_types(1, 10, 0, 0, 2, 1));
    ai_reset_revealed_moves();
    assert(!bai_predicted_types(1, 11, 2, 4, 2, 0));
    assert(!bai_switch_loop(1,1,1,1,0,100));
    assert(!bai_switch_loop(1,1,2,3,0,100));
    assert(!bai_switch_loop(1,1,2,3,0,100));
    assert(bai_switch_loop(1,1,3,1,0,100));
    assert(!bai_switch_loop(1,1,4,3,0,90));
    assert(!bai_switch_loop(2,1,5,1,0,90));
    reset();
    /* AI-11/12. Same-side, current-turn trainer choices only. */
    foes=2; allies=1; fixture_mons[2].damage=65;
    assert(danger(349)); fixture_mons[2].blocked=1; assert(!danger(349));
    fixture_mons[1].damage=100; assert(score(435)<0);
    fixture_mons[1].damage=0; fixture_mons[3].ability=78; assert(score(435)>0);
    fixture_mons[1].damage=40; fixture_mons[3].damage=110; fixture_mons[3].speed=130;
    _Alignas(8) uint8_t storage[224]={0};
    uint8_t* ai = storage+4;
    *(void**)(ai+0xb4)=fixture_mons;
    *(void**)(ai+0xbc)=&fixture_mons[3];
    ai[0x94]=3;
    ai[0x46]=255;
    assert(Hook_AI_RecordChoice(ai)==ai && score(33)==0);
    ai[0x46]=0;
    assert(Hook_AI_RecordChoice(ai)==ai);
    unsigned target=255;
    assert(!bai_partner_plan((uintptr_t)fixture_mons,turn,0,3,3,&target));
    assert(!bai_partner_plan((uintptr_t)fixture_mons,turn,1,3,5,&target));
    assert(score(33)<0); ++turn; assert(score(33)==0);
    bai_record_plan((uintptr_t)fixture_mons,turn,3,3,435,0);
    assert(score(182)>0);
    bai_record_plan((uintptr_t)fixture_mons,turn,3,3,182,3);
    assert(score(435)==0);
    ai_reset_revealed_moves(); assert(score(435)<0);
    fixture_mons[0].speed=160; assert(score(366)>0); fixture_room=1; assert(score(366)<0);
    fixture_mons[1].last=182; assert(score(182)<0);
    for (int i=0; i<50; ++i) { assert(score(435)<0); assert(!danger(349)); }
    /* 25% heals (Life Dew 791 / Jungle Healing 816), Strength Sap (668), and Psychic Terrain priority block */
    reset();
    fixture_mons[1].hp=40; fixture_mons[0].damage=70; fixture_mons[0].speed=80;
    assert(score(105) > 0);  /* 50% Recover: 40+50=90 > 70 -> survives */
    assert(score(791) < 0);  /* 25% Life Dew: 40+25=65 <= 70 -> faints */
    fixture_mons[1].hp=100; fixture_mons[1].status=1;
    assert(score(816) > 0);  /* Jungle Healing cures status even at full HP */
    fixture_mons[1].status=0;
    assert(score(816) < 0);
    assert(score(668) == 0); /* Strength Sap at full HP still drops target Atk */
    fixture_mons[0].stage=0;
    assert(score(668) < 0);  /* Strength Sap fails at -6 Atk */
    reset();
    fixture_mons[0].move=420; fixture_mons[0].damage=120; /* Priority Ice Shard OHKO */
    assert(danger(349) && score(349) < 0);
    fixture_terrain=4; /* Psychic Terrain blocks priority on grounded user */
    assert(!danger(349) && score(349) == 0);
}
