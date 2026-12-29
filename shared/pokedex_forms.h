#ifndef BB2_POKEDEX_FORMS_H
#define BB2_POKEDEX_FORMS_H

#include <stdint.h>

typedef struct {
    uint16_t species;
    uint16_t form;
    uint16_t egg_idx;
} EggFormEntry;

// Exact regional/alternate form Egg Move index table matching a/2/9/6[58]+0x1474 (verified by verify_rom.py!)
static const EggFormEntry kEggFormTable[] = {
    {   19u,  1u, 1086u }, {   20u,  1u, 1086u }, {   27u,  1u, 1087u }, {   28u,  1u, 1087u },
    {   37u,  1u, 1088u }, {   38u,  1u, 1088u }, {   50u,  1u, 1089u }, {   51u,  1u, 1089u },
    {   52u,  1u, 1090u }, {   52u,  2u, 1091u }, {   53u,  1u, 1090u }, {   58u,  1u, 1092u },
    {   59u,  1u, 1092u }, {   74u,  1u, 1093u }, {   75u,  1u, 1093u }, {   76u,  1u, 1093u },
    {   77u,  1u, 1094u }, {   78u,  1u, 1094u }, {   79u,  1u, 1095u }, {   80u,  1u, 1095u },
    {   83u,  1u, 1096u }, {   88u,  1u, 1097u }, {   89u,  1u, 1097u }, {  100u,  1u, 1098u },
    {  101u,  1u, 1098u }, {  128u,  1u, 1099u }, {  128u,  2u, 1100u }, {  128u,  3u, 1101u },
    {  194u,  1u, 1102u }, {  199u,  1u, 1095u }, {  211u,  1u, 1103u }, {  215u,  1u, 1104u },
    {  222u,  1u, 1105u }, {  263u,  1u, 1106u }, {  264u,  1u, 1106u }, {  550u,  2u, 1107u },
    {  554u,  1u, 1108u }, {  555u,  2u, 1108u }, {  562u,  1u, 1109u }, {  570u,  1u, 1110u },
    {  571u,  1u, 1110u }, {  618u,  1u, 1111u }, {  929u,  1u, 1112u }, {  929u,  2u, 1113u },
    {  929u,  3u, 1114u }, {  930u,  1u, 1115u }, {  930u,  2u, 1116u }, {  930u,  3u, 1117u },
    {  941u,  1u, 1118u }, {  941u,  2u, 1119u },
};

static uint32_t resolve_entry_idx(uint32_t species, uint32_t form, uint16_t form_base, uint8_t form_cnt) {
    if (form > 0u && form < form_cnt && form_base > 0u) {
        return (uint32_t)form_base + (form - 1u);
    }
    return species;
}

static uint32_t resolve_egg_idx(uint32_t species, uint32_t form) {
    if (form > 0u) {
        for (uint32_t i = 0u; i < sizeof(kEggFormTable) / sizeof(kEggFormTable[0]); i++) {
            if (kEggFormTable[i].species == species && kEggFormTable[i].form == form) {
                return kEggFormTable[i].egg_idx;
            }
        }
    }
    return species;
}

#endif
