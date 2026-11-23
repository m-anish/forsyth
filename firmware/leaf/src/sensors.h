/* sensors.h — Board B I2C environmental sensors. Priority stack (env_read):
 *   temp: a dedicated SHTx (SHT4x / SHT3x-DIS / SHTC3) if present, else the
 *         MS5607's die temperature, else the BMx280's
 *   rh:   a dedicated SHTx if present, else a BME280 (BMP280 has no humidity)
 *   pressure: the MS5607 (Board B rev0 U2) if present, else a BMx280 (BME280
 *             0x60 / BMP280 0x58) on the J5 fallback pads
 * All read fns return 0 on success.
 *
 * Board B rev0 carries an SHT40 at 0x44 and an MS5607-02BA03 at 0x76. A
 * BMx280 on J5 sits at 0x76 or 0x77; at 0x76 it only works with U2 absent.  */
#ifndef FORSYTH_SENSORS_H
#define FORSYTH_SENSORS_H

#include <stdint.h>

#define SHTC3_ADDR  0x70
/* SHT4x lives at 0x44 (-AD1B, Board B U1) or 0x45 (-BD1B); SHT3x-DIS at 0x44
 * (ADDR low) or 0x45 (ADDR high). sht_read tries the SHT4x first.           */
#define MS5607_ADDR 0x76   /* CSB tied to VBAT selects 0x76 (CSB low = 0x77)  */
/* BMx280: 0x77 is probed first, then 0x76 — but 0x76 only when no MS5607 is
 * there; see bme280_init.                                                   */

/* env_read result bits */
#define ENV_TEMP   0x01
#define ENV_RH     0x02
#define ENV_PRESS  0x04
#define ENV_XCHECK 0x08   /* BOTH temp sources answered; *temp_delta_x100 set */

uint8_t shtc3_read(int16_t *temp_c_x100, uint16_t *rh_x100);
uint8_t sht4x_read(uint8_t addr, int16_t *temp_c_x100, uint16_t *rh_x100);
uint8_t sht3x_read(uint8_t addr, int16_t *temp_c_x100, uint16_t *rh_x100);
uint8_t sht_read(int16_t *temp_c_x100, uint16_t *rh_x100);   /* SHT4x, SHT3x, SHTC3 */

uint8_t ms5607_init(void);                                    /* reset + PROM + CRC-4 */
uint8_t ms5607_read(int16_t *temp_c_x100, uint32_t *pa);

uint8_t bme280_init(void);                                    /* trimming + config */
uint8_t bmx_read(int16_t *temp_c_x100, uint16_t *rh_x100,
                 uint32_t *pa, uint8_t *has_rh);              /* BMP280/BME280 */

/* Pure maths, no I/O — test/sensors_math_check.c runs these on the host.
 * ms5607_crc4: TE AN520 over the 8 PROM words, low nibble of word 7 masked
 *   out; returns the 4-bit CRC to compare with that nibble.
 * ms5607_compensate: C = the 8 PROM words (C1..C6 at [1]..[6]); returns
 *   TEMP in 0.01 °C and P in Pa (= 0.01 mbar), second order included.
 * sht4x_convert: raw counts (T first) -> 0.01 °C, 0.01 %RH clamped 0..100. */
uint8_t ms5607_crc4(const uint16_t w[8]);
void    ms5607_compensate(const uint16_t C[8], uint32_t D1, uint32_t D2,
                          int32_t *temp_x100, int32_t *p_pa);
void    sht4x_convert(uint16_t traw, uint16_t hraw,
                      int16_t *temp_c_x100, uint16_t *rh_x100);

/* Combined read with the priority stack; returns an ENV_* bitmask of valid
 * fields. temp_delta_x100 receives (SHTx - pressure sensor's T) °C ×100 —
 * the MS5607 if present, else the BMx280 — and is only meaningful when
 * ENV_XCHECK is set, i.e. when both answered, which is the only time their
 * disagreement means anything.                                              */
uint8_t env_read(int16_t *temp_c_x100, uint16_t *rh_x100, uint32_t *pa,
                 int16_t *temp_delta_x100);

#endif
