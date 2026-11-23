#include <stdint.h>
#include "sensors.h"

/* SENSORS_HOST_TEST builds only the pure maths at the bottom of this file, on
 * the host (test/sensors_math_check.c). Everything that touches the bus is
 * AVR-only.                                                                 */
#ifndef SENSORS_HOST_TEST
#include <util/delay.h>
#include <string.h>

#include "twi.h"
#include "config.h"
#include "hal.h"

/* ============ Sensirion T/RH: SHT4x, SHT3x-DIS, SHTC3 =====================
 * All three share the CRC (poly 0x31, init 0xFF) and the T-first 6-byte
 * frame. They differ in address, command set and (SHT4x) the RH formula.
 *
 * The SHT4x is probed FIRST, and once an address has answered as one, it is
 * never sent an SHT3x command again. That ordering is not taste: the SHT3x
 * single-shot command 0x24 0x00 starts with a byte that an SHT4x reads as
 * "heater on at 20 mW for 1 s, then measure". Sent to Board B's SHT40 every
 * report, it would cook the tongue the sensor sits on. The reverse is safe:
 * an SHT3x receiving the lone byte 0xFD ignores the incomplete command and
 * NACKs the read that follows, so the probe falls through cleanly.
 * This is the dedicated T/RH owner in the priority stack.                   */

static uint8_t sht_crc8(const uint8_t *d, uint8_t n)   /* poly 0x31, init 0xFF */
{
    uint8_t crc = 0xFF;
    while (n--) {
        crc ^= *d++;
        for (uint8_t i = 0; i < 8; i++)
            crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x31) : (uint8_t)(crc << 1);
    }
    return crc;
}

static uint8_t sht_crc_ok(const uint8_t d[6])
{
    return sht_crc8(d, 2) == d[2] && sht_crc8(d + 3, 2) == d[5];
}

/* SHT3x / SHTC3: raw counts (T first, RH second) -> centi-°C / centi-%RH */
static void sht_convert(const uint8_t d[6], int16_t *temp_c_x100, uint16_t *rh_x100)
{
    uint16_t traw = ((uint16_t)d[0] << 8) | d[1];
    uint16_t hraw = ((uint16_t)d[3] << 8) | d[4];
    int32_t t = -4500 + (int32_t)(((uint64_t)traw * 17500) >> 16);
    *temp_c_x100 = (int16_t)(t + g_cfg.temp_offset_x100);
    *rh_x100 = (uint16_t)(((uint32_t)hraw * 10000UL) >> 16);
}

static uint8_t shtc3_cmd(uint16_t c)
{
    uint8_t b[2] = { (uint8_t)(c >> 8), (uint8_t)c };
    return twi_write(SHTC3_ADDR, b, 2);
}

uint8_t shtc3_read(int16_t *temp_c_x100, uint16_t *rh_x100)
{
    if (shtc3_cmd(0x3517)) return 1;                       /* wakeup */
    _delay_ms(1);
    if (shtc3_cmd(0x7866)) { shtc3_cmd(0xB098); return 1; }/* measure, T first */
    _delay_ms(15);
    uint8_t d[6];
    if (twi_read(SHTC3_ADDR, d, 6)) { shtc3_cmd(0xB098); return 1; }
    shtc3_cmd(0xB098);                                     /* sleep */
    if (!sht_crc_ok(d)) return 1;
    sht_convert(d, temp_c_x100, rh_x100);
    return 0;
}

/* SHT4x: one-byte commands; 0xFD = T + RH at high precision, 8.3 ms max.
 * The part drops back to idle (~0.08 uA) by itself, so there is no sleep
 * command to send. Returns 0 on success, 1 when nothing answered (address or
 * read header NACKed), 2 when data came back with a bad CRC. 2 is still proof
 * that an SHT4x is at addr, which is what sht_read() needs to know.          */
uint8_t sht4x_read(uint8_t addr, int16_t *temp_c_x100, uint16_t *rh_x100)
{
    uint8_t cmd = 0xFD;
    if (twi_write(addr, &cmd, 1)) return 1;
    _delay_ms(10);
    uint8_t d[6];
    if (twi_read(addr, d, 6)) return 1;
    if (!sht_crc_ok(d)) return 2;
    sht4x_convert(((uint16_t)d[0] << 8) | d[1], ((uint16_t)d[3] << 8) | d[4],
                  temp_c_x100, rh_x100);
    *temp_c_x100 = (int16_t)(*temp_c_x100 + g_cfg.temp_offset_x100);
    return 0;
}

uint8_t sht3x_read(uint8_t addr, int16_t *temp_c_x100, uint16_t *rh_x100)
{
    uint8_t cmd[2] = { 0x24, 0x00 };            /* single-shot, high-rep, clk-stretch off.
                                                   NEVER to an SHT4x: see the top. */
    if (twi_write(addr, cmd, 2)) return 1;
    _delay_ms(16);                              /* high repeatability: max 15.5 ms */
    uint8_t d[6];
    if (twi_read(addr, d, 6)) return 1;
    if (!sht_crc_ok(d)) return 1;
    sht_convert(d, temp_c_x100, rh_x100);
    return 0;
}

/* Which part answered, latched for the life of this boot so a part is only
 * ever sent its own commands. 0 = not found yet (probe again next read).    */
#define SHT_T4  1
#define SHT_T3  2
#define SHT_TC3 3
static uint8_t sht_type, sht_addr;

uint8_t sht_read(int16_t *temp_c_x100, uint16_t *rh_x100)
{
    switch (sht_type) {
    case SHT_T4:  return sht4x_read(sht_addr, temp_c_x100, rh_x100) != 0;
    case SHT_T3:  return sht3x_read(sht_addr, temp_c_x100, rh_x100);
    case SHT_TC3: return shtc3_read(temp_c_x100, rh_x100);
    }
    for (uint8_t a = 0x44; a <= 0x45; a++) {     /* SHT4x first, both addresses */
        uint8_t r = sht4x_read(a, temp_c_x100, rh_x100);
        if (r != 1) { sht_type = SHT_T4; sht_addr = a; return r != 0; }
    }
    for (uint8_t a = 0x44; a <= 0x45; a++) {     /* then SHT3x, ADDR low / high */
        if (sht3x_read(a, temp_c_x100, rh_x100) == 0) {
            sht_type = SHT_T3; sht_addr = a; return 0;
        }
    }
    if (shtc3_read(temp_c_x100, rh_x100) == 0) { sht_type = SHT_TC3; return 0; }
    return 1;
}

/* ================ TE MS5607-02BA03 (0x76), Board B rev0 U2 ================
 * Reset, PROM C1..C6 with TE AN520's CRC-4, then D1 (pressure) and D2
 * (temperature) at OSR 4096 and the datasheet's first- and second-order
 * compensation (ms5607_compensate, at the bottom). The MS5607's constants,
 * NOT the MS5611's: an MS5611 fitted at U2 would read wrong.
 *
 * Power: the part has no sleep command and needs none. After every
 * conversion, and after reset, it drops to standby by itself (0.02 uA typ,
 * 0.14 uA max at 25 °C). A failed ADC read leaves nothing running: the
 * conversion finishes inside 9.04 ms and the part goes to standby anyway.
 *
 * Every byte written to this part is a command; it has no register map.
 * That is why the MS5607 gets the first claim on 0x76 and the Bosch chip-ID
 * read (write 0xD0) goes there only when this probe has failed (see
 * bme280_init). The reverse direction is harmless: to a BMx280, 0x1E and
 * 0xA0..0xAE are register-pointer writes and the 2-byte reads are reads.   */

static struct {
    uint16_t C[8];                              /* PROM words; C1..C6 at [1]..[6] */
    uint8_t  ok;                                /* latched: PROM in RAM, part identified */
} ms;

static uint8_t ms_cmd(uint8_t c) { return twi_write(MS5607_ADDR, &c, 1); }

/* 0 = MS5607 found and PROM valid; 1 = nothing answered at 0x76;
 * 2 = something answered but did not read back as an MS5607.               */
static uint8_t ms5607_probe(void)
{
    if (ms_cmd(0x1E)) return 1;                 /* reset: reloads PROM, 2.8 ms */
    _delay_ms(4);
    uint16_t w[8];
    for (uint8_t i = 0; i < 8; i++) {           /* PROM read: command, then a separate read */
        uint8_t b[2];
        if (ms_cmd((uint8_t)(0xA0 + 2 * i)) || twi_read(MS5607_ADDR, b, 2)) return 2;
        w[i] = ((uint16_t)b[0] << 8) | b[1];
    }
    if (ms5607_crc4(w) != (w[7] & 0x0F)) return 2;
    /* All-zero words pass the CRC-4 (it is 0 for them), and all-zero is what
     * a BMx280 at 0x76 hands back from its unused 0xA2.. registers. A real
     * part never has a zero or blank coefficient.                           */
    for (uint8_t i = 1; i <= 6; i++)
        if (w[i] == 0 || w[i] == 0xFFFF) return 2;
    memcpy(ms.C, w, sizeof w);
    ms.ok = 1;
    return 0;
}

uint8_t ms5607_init(void)
{
    uint8_t r = ms5607_probe();
    if (r == 2) r = ms5607_probe();             /* one retry if a device answered */
    return r;
}

/* Start a conversion, wait it out, read the 24-bit result. A result of 0
 * means the ADC was read before the conversion finished (or the command was
 * lost), which the datasheet defines as the "not ready" answer.             */
static uint8_t ms_adc(uint8_t conv, uint32_t *out)
{
    if (ms_cmd(conv)) return 1;
    _delay_ms(10);                              /* OSR 4096: 9.04 ms max */
    uint8_t b[3];
    if (ms_cmd(0x00) || twi_read(MS5607_ADDR, b, 3)) return 1;
    *out = ((uint32_t)b[0] << 16) | ((uint32_t)b[1] << 8) | b[2];
    return *out == 0;
}

uint8_t ms5607_read(int16_t *temp_c_x100, uint32_t *pa)
{
    if (!ms.ok && ms5607_init()) return 1;
    uint32_t D1, D2;
    if (ms_adc(0x48, &D1) || ms_adc(0x58, &D2)) {   /* D1 = P, D2 = T, OSR 4096 */
        ms_cmd(0x1E);                           /* reset a confused sequencer; PROM is in RAM */
        return 1;
    }
    int32_t T, P;
    ms5607_compensate(ms.C, D1, D2, &T, &P);
    /* The part's own range is -40..85 °C and 10..1200 mbar. Outside it the
     * numbers are a bus or conversion fault, not weather.                   */
    if (T < -4000 || T > 8500 || P < 1000 || P > 120000) return 1;
    *temp_c_x100 = (int16_t)(T + g_cfg.temp_offset_x100);
    *pa = (uint32_t)P;
    return 0;
}

/* ================ BMP280 (0x58) / BME280 (0x60) ===========================
 * BMP280 = temp + pressure; BME280 adds humidity. Bosch integer compensation,
 * forced mode (one conversion per call, auto-sleep). We expose temp, pressure,
 * and — on a BME280 — humidity, so the priority stack can fall back to it.
 * On Board B rev0 this is the J5 fallback module only.                      */

static struct {
    uint16_t T1; int16_t T2, T3;
    uint16_t P1; int16_t P2, P3, P4, P5, P6, P7, P8, P9;
    uint8_t  H1; int16_t H2; uint8_t H3; int16_t H4, H5; int8_t H6;
    uint8_t  ok;
    uint8_t  has_rh;                            /* 1 = BME280 (humidity), 0 = BMP280 */
    uint8_t  addr;                              /* 0x76 or 0x77, set when ok */
} cal;

static uint8_t bosch_id_ok(uint8_t addr)
{
    uint8_t id;
    if (twi_reg_read(addr, 0xD0, &id) || (id != 0x60 && id != 0x58)) return 0;
    cal.has_rh = (id == 0x60);                  /* 0x60 = BME280, 0x58 = BMP280 */
    return 1;
}

/* 0x77 first: on Board B nothing else lives there. 0x76 is the MS5607's, so
 * the Bosch ID read goes there only when the MS5607 probe has just said
 * "something answers at 0x76 and it is not an MS5607" — never on a board
 * whose MS5607 works, and never when 0x76 is empty.
 *
 * Can 0xD0 upset an MS5607 whose PROM read failed? 0xD0 is not one of its
 * commands (0x1E, 0x40..0x58, 0x00, 0xA0..0xAE); the part has no writable
 * state, and the next ms5607 probe starts with a reset. Can it misidentify
 * one? Only if the byte the MS5607 returns happens to be 0x58 or 0x60 AND the
 * trimming read that follows yields a nonzero, non-blank dig_T1 and dig_P1 —
 * checked below before anything is written to the device.                  */
uint8_t bme280_init(void)
{
    uint8_t a = 0x77;
    if (!bosch_id_ok(a)) {
        if (ms.ok || ms5607_init() != 2) return 1;
        a = MS5607_ADDR;
        if (!bosch_id_ok(a)) return 1;
    }

    uint8_t reg = 0x88, buf[24];
    if (twi_write_read(a, &reg, 1, buf, 24)) return 1;
    cal.T1 = (uint16_t)(buf[0]  | (buf[1]  << 8));
    cal.T2 = (int16_t) (buf[2]  | (buf[3]  << 8));
    cal.T3 = (int16_t) (buf[4]  | (buf[5]  << 8));
    cal.P1 = (uint16_t)(buf[6]  | (buf[7]  << 8));
    cal.P2 = (int16_t) (buf[8]  | (buf[9]  << 8));
    cal.P3 = (int16_t) (buf[10] | (buf[11] << 8));
    cal.P4 = (int16_t) (buf[12] | (buf[13] << 8));
    cal.P5 = (int16_t) (buf[14] | (buf[15] << 8));
    cal.P6 = (int16_t) (buf[16] | (buf[17] << 8));
    cal.P7 = (int16_t) (buf[18] | (buf[19] << 8));
    cal.P8 = (int16_t) (buf[20] | (buf[21] << 8));
    cal.P9 = (int16_t) (buf[22] | (buf[23] << 8));
    if (cal.T1 == 0 || cal.T1 == 0xFFFF || cal.P1 == 0 || cal.P1 == 0xFFFF)
        return 1;                               /* not real trimming: write nothing */

    if (cal.has_rh) {                           /* BME280 humidity trimming (0xA1, 0xE1..0xE7) */
        uint8_t h1; if (twi_reg_read(a, 0xA1, &h1)) return 1; cal.H1 = h1;
        uint8_t e[7], er = 0xE1;
        if (twi_write_read(a, &er, 1, e, 7)) return 1;
        cal.H2 = (int16_t)(e[0] | (e[1] << 8));
        cal.H3 = e[2];
        cal.H4 = (int16_t)(((int16_t)(int8_t)e[3] << 4) | (e[4] & 0x0F));
        cal.H5 = (int16_t)(((int16_t)(int8_t)e[5] << 4) | (e[4] >> 4));
        cal.H6 = (int8_t)e[6];
        twi_reg_write(a, 0xF2, 0x01);           /* humidity osrs ×1 (must precede 0xF4) */
    } else {
        twi_reg_write(a, 0xF2, 0x00);
    }
    twi_reg_write(a, 0xF5, 0x00);               /* IIR filter off (readings 5 min apart) */
    cal.addr = a;
    cal.ok = 1;
    return 0;
}

uint8_t bmx_read(int16_t *temp_c_x100, uint16_t *rh_x100, uint32_t *pa, uint8_t *has_rh)
{
    if (!cal.ok && bme280_init()) return 1;
    const uint8_t a = cal.addr;
    if (cal.has_rh) twi_reg_write(a, 0xF2, 0x01);   /* re-arm before each forced conv */
    if (twi_reg_write(a, 0xF4, (0x01 << 5) | (0x01 << 2) | 0x01))
        return 1;                               /* forced mode: T ×1, P ×1 */
    _delay_ms(12);
    uint8_t st, tries = 10;
    do {
        if (twi_reg_read(a, 0xF3, &st)) return 1;
        if (!(st & 0x08)) break;
        _delay_ms(2);
    } while (--tries);

    uint8_t reg = 0xF7, d[8];
    if (twi_write_read(a, &reg, 1, d, 8)) return 1;  /* P[3] T[3] H[2] */
    int32_t adc_P = ((int32_t)d[0] << 12) | ((int32_t)d[1] << 4) | (d[2] >> 4);
    int32_t adc_T = ((int32_t)d[3] << 12) | ((int32_t)d[4] << 4) | (d[5] >> 4);
    int32_t adc_H = ((int32_t)d[6] << 8) | d[7];

    /* temperature — t_fine also feeds P and H (Bosch datasheet §4.2.3) */
    int32_t v1 = ((((adc_T >> 3) - ((int32_t)cal.T1 << 1))) * (int32_t)cal.T2) >> 11;
    int32_t v2 = (((((adc_T >> 4) - (int32_t)cal.T1) *
                    ((adc_T >> 4) - (int32_t)cal.T1)) >> 12) * (int32_t)cal.T3) >> 14;
    int32_t t_fine = v1 + v2;
    int32_t T = (t_fine * 5 + 128) >> 8;        /* 0.01 °C */
    *temp_c_x100 = (int16_t)(T + g_cfg.temp_offset_x100);

    /* pressure (Q24.8 -> Pa) */
    int64_t p1 = (int64_t)t_fine - 128000;
    int64_t p2 = p1 * p1 * (int64_t)cal.P6;
    p2 += (p1 * (int64_t)cal.P5) << 17;
    p2 += (int64_t)cal.P4 << 35;
    p1 = ((p1 * p1 * (int64_t)cal.P3) >> 8) + ((p1 * (int64_t)cal.P2) << 12);
    p1 = ((((int64_t)1 << 47) + p1) * (int64_t)cal.P1) >> 33;
    if (p1 == 0) return 1;
    int64_t p = 1048576 - adc_P;
    p = (((p << 31) - p2) * 3125) / p1;
    p1 = ((int64_t)cal.P9 * (p >> 13) * (p >> 13)) >> 25;
    p2 = ((int64_t)cal.P8 * p) >> 19;
    p = ((p + p1 + p2) >> 8) + ((int64_t)cal.P7 << 4);
    *pa = (uint32_t)(p >> 8);

    /* humidity (BME280 only) — Bosch integer compensation */
    *has_rh = cal.has_rh;
    if (cal.has_rh) {
        int32_t vx = t_fine - 76800;
        vx = (((((adc_H << 14) - ((int32_t)cal.H4 << 20) - ((int32_t)cal.H5 * vx))
                + 16384) >> 15) *
              (((((((vx * (int32_t)cal.H6) >> 10) *
                   (((vx * (int32_t)cal.H3) >> 11) + 32768)) >> 10)
                 + 2097152) * (int32_t)cal.H2 + 8192) >> 14));
        vx -= (((((vx >> 15) * (vx >> 15)) >> 7) * (int32_t)cal.H1) >> 4);
        if (vx < 0) vx = 0;
        if (vx > 419430400) vx = 419430400;
        uint32_t h = (uint32_t)(vx >> 12);      /* Q22.10 = %RH × 1024 */
        *rh_x100 = (uint16_t)((h * 100) >> 10); /* %RH × 100 */
    }
    return 0;
}

/* Priority stack: a dedicated SHTx owns T/RH; the MS5607 owns pressure, with
 * a BMx280 behind it; the pressure part's temperature is the T fallback (and a
 * BME280 the RH fallback) when no SHTx answers. Returns a bitmask of which of
 * ENV_TEMP | ENV_RH | ENV_PRESS are valid.
 * The MS5607 is read BEFORE the BMx280 so that it has made its claim on 0x76
 * before bme280_init() could probe there.                                   */
uint8_t env_read(int16_t *temp_c_x100, uint16_t *rh_x100, uint32_t *pa,
                 int16_t *temp_delta_x100)
{
    uint8_t have = 0;

    int16_t st_t; uint16_t st_rh;
    uint8_t sht_ok = (sht_read(&st_t, &st_rh) == 0);

    int16_t mt; uint32_t mp;                    /* skip once a BMx280 owns 0x76 */
    uint8_t ms_ok = !(cal.ok && cal.addr == MS5607_ADDR) &&
                    (ms5607_read(&mt, &mp) == 0);

    int16_t bt; uint16_t brh; uint32_t bp; uint8_t bme_rh = 0;
    uint8_t bmx_ok = (bmx_read(&bt, &brh, &bp, &bme_rh) == 0);

    if (ms_ok)       { *pa = mp; have |= ENV_PRESS; }       /* pressure: MS5607 first */
    else if (bmx_ok) { *pa = bp; have |= ENV_PRESS; }

    if (sht_ok)      { *temp_c_x100 = st_t; have |= ENV_TEMP; }   /* temp: SHTx first */
    else if (ms_ok)  { *temp_c_x100 = mt;   have |= ENV_TEMP; }
    else if (bmx_ok) { *temp_c_x100 = bt;   have |= ENV_TEMP; }

    if (sht_ok)                 { *rh_x100 = st_rh; have |= ENV_RH; }  /* rh: SHTx first */
    else if (bmx_ok && bme_rh)  { *rh_x100 = brh;   have |= ENV_RH; }

    /* Cross-check. The stack above DISCARDS the pressure part's temperature
     * whenever an SHTx answers, so a drifting-but-responsive SHTx outranks a
     * healthy second sensor and nothing notices. Both numbers are already in
     * hand here, so the disagreement costs one subtraction. The second
     * sensor is the MS5607 when it answered, else the BMx280. Only
     * meaningful when both answered: with one device there is nothing to
     * disagree with.
     * No overflow risk — all are sensor-converted °C ×100 (SHT range
     * -4500..13000, MS5607 range-checked -4000..8500, BMx280 similar), so the
     * difference stays well inside int16 even at the extremes.             */
    if (sht_ok && (ms_ok || bmx_ok)) {
        *temp_delta_x100 = (int16_t)(st_t - (ms_ok ? mt : bt));
        have |= ENV_XCHECK;
    }

    return have;
}

#endif /* !SENSORS_HOST_TEST */

/* ================ pure maths (also built on the host) ===================== */

/* SHT4x datasheet §4.6: T = -45 + 175·S/65535 °C, RH = -6 + 125·S/65535 %,
 * clamped to 0..100 (the formula runs past both ends by design). */
void sht4x_convert(uint16_t traw, uint16_t hraw,
                   int16_t *temp_c_x100, uint16_t *rh_x100)
{
    *temp_c_x100 = (int16_t)(-4500 + (int32_t)((17500UL * traw) / 65535UL));
    int32_t h = -600 + (int32_t)((12500UL * hraw) / 65535UL);
    if (h < 0) h = 0;
    if (h > 10000) h = 10000;
    *rh_x100 = (uint16_t)h;
}

/* TE AN520 CRC-4 over the 16 PROM bytes, word 7's CRC nibble excluded. */
uint8_t ms5607_crc4(const uint16_t w[8])
{
    uint16_t rem = 0;
    for (uint8_t i = 0; i < 16; i++) {
        uint16_t word = (i == 15) ? (w[7] & 0xFF00) : w[i >> 1];
        rem ^= (i & 1) ? (word & 0x00FF) : (word >> 8);
        for (uint8_t b = 0; b < 8; b++)
            rem = (rem & 0x8000) ? (uint16_t)((rem << 1) ^ 0x3000) : (uint16_t)(rem << 1);
    }
    return (uint8_t)((rem >> 12) & 0x0F);
}

/* MS5607-02BA03 datasheet, "Pressure and temperature calculation" and
 * "Second order temperature compensation". int64 throughout. Right shifts of
 * negative values floor (gcc), where the datasheet's "/ 2^n" would truncate
 * toward zero: at most 1 LSB apart, and the same as the bench script's //.
 *   dT   = D2 - C5·2^8
 *   TEMP = 2000 + dT·C6/2^23                     (0.01 °C)
 *   OFF  = C2·2^17 + C4·dT/2^6                   (MS5611: 2^16, 2^7)
 *   SENS = C1·2^16 + C3·dT/2^7                   (MS5611: 2^15, 2^8)
 *   TEMP < 20 °C:   T2 = dT²/2^31, OFF2 = 61·(TEMP-2000)²/2^4,
 *                   SENS2 = 2·(TEMP-2000)²
 *   TEMP < -15 °C:  OFF2 += 15·(TEMP+1500)², SENS2 += 8·(TEMP+1500)²
 *   P    = (D1·SENS/2^21 - OFF)/2^15             (0.01 mbar = Pa)          */
void ms5607_compensate(const uint16_t C[8], uint32_t D1, uint32_t D2,
                       int32_t *temp_x100, int32_t *p_pa)
{
    int64_t dT   = (int64_t)D2 - ((int64_t)C[5] << 8);
    int64_t TEMP = 2000 + ((dT * C[6]) >> 23);
    int64_t OFF  = ((int64_t)C[2] << 17) + ((dT * C[4]) >> 6);
    int64_t SENS = ((int64_t)C[1] << 16) + ((dT * C[3]) >> 7);

    if (TEMP < 2000) {
        int64_t T2    = (dT * dT) >> 31;
        int64_t sq    = (TEMP - 2000) * (TEMP - 2000);
        int64_t OFF2  = (61 * sq) >> 4;
        int64_t SENS2 = 2 * sq;
        if (TEMP < -1500) {
            int64_t sq2 = (TEMP + 1500) * (TEMP + 1500);
            OFF2  += 15 * sq2;
            SENS2 += 8 * sq2;
        }
        TEMP -= T2;
        OFF  -= OFF2;
        SENS -= SENS2;
    }

    *temp_x100 = (int32_t)TEMP;
    *p_pa = (int32_t)(((((int64_t)D1 * SENS) >> 21) - OFF) >> 15);
}
