#ifndef BB2_CGEAR_COUNTER_H
#define BB2_CGEAR_COUNTER_H

#ifdef __cplusplus
extern "C" {
#endif

/* Collection r29.1 C-Gear Encounter Counter (while C-Gear is off):
 *   - Tap middle area: +1 (up to 9999), double-size crisp digits + "+10" button below
 *   - Tap "+10" button: +10 (up to 9999)
 *   - Tap battery circle (top-right): reset to 0
 *   - RAM-only session counter (never written to save.sav). */
void bb2_cgear_counter_init(void);
void bb2_cgear_counter_update(void);
void bb2_cgear_counter_release(void);

#ifdef __cplusplus
}
#endif

#endif /* BB2_CGEAR_COUNTER_H */
