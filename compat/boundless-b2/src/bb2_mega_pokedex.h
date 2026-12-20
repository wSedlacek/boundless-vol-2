#ifndef BB2_MEGA_POKEDEX_H
#define BB2_MEGA_POKEDEX_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Self-gated Mega / Primal / Ultra / Gigantamax Pokédex support (Layer 2 Vol. II):
 * Maps all 130 Mega forms to a/0/0/2[442] (entries) & a/0/0/2[450] (form names)
 * indices 1271..1400 whenever a/0/0/2[442] has >= 1401 strings. */
bool bb2_mega_dex_bank_ready(void);
int bb2_mega_dex_find_slot(uint16_t species, uint16_t form);
uint16_t bb2_mega_dex_min_form_count(uint16_t species);
uint32_t bb2_mega_dex_form_msg_id(uint16_t species, uint16_t form, uint32_t fallback_id);
void bb2_mega_dex_register_seen(uint16_t species, uint16_t form, bool is_shiny);

#ifdef __cplusplus
}
#endif

#endif /* BB2_MEGA_POKEDEX_H */
