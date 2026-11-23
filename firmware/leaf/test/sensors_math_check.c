/* sensors_math_check.c — host-side check of the pure sensor maths in
 * src/sensors.c (built with -DSENSORS_HOST_TEST, so no AVR headers).
 *   make check          (from firmware/leaf)
 * Exits nonzero on any failure. Pass --dump to also print a table of
 * (D1, D2, TEMP, P) that a second, independent implementation can be fed.  */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include "sensors.h"

static int fails;
#define CHECK(cond, ...) do { if (!(cond)) { fails++; printf("FAIL: " __VA_ARGS__); printf("\n"); } } while (0)

/* Datasheet formulas written out a second way, in double precision with the
 * datasheet's integer storage: each value the datasheet keeps in an int32 or
 * int64 is rounded where it is stored, because the second-order terms square
 * the INTEGER TEMP. Rounding is floor, matching the code's arithmetic shifts
 * (and the bench script's //), so agreement should be exact; 1 LSB is
 * allowed for the double's 53-bit mantissa on the ~2^57 D1*SENS product.
 * (Truncating toward zero instead moves TEMP by 1 LSB below 0 °C, and the
 * squared terms carry that into P: up to ~6 Pa at the top of this sweep, an
 * order of magnitude under the part's +-2 mbar accuracy.)
 * Covers the second-order branch the worked example misses.                */
static double tr(double x) { return floor(x); }

static void ref_compensate(const uint16_t C[8], double D1, double D2,
                           double *T_out, double *P_out)
{
    double dT   = D2 - C[5] * 256.0;
    double TEMP = tr(2000 + dT * C[6] / 8388608.0);            /* 2^23 */
    double OFF  = tr(C[2] * 131072.0 + C[4] * dT / 64.0);      /* 2^17, 2^6 */
    double SENS = tr(C[1] * 65536.0  + C[3] * dT / 128.0);     /* 2^16, 2^7 */
    if (TEMP < 2000) {
        double T2    = tr(dT * dT / 2147483648.0);             /* 2^31 */
        double OFF2  = tr(61 * (TEMP - 2000) * (TEMP - 2000) / 16.0);
        double SENS2 = 2 * (TEMP - 2000) * (TEMP - 2000);
        if (TEMP < -1500) {
            OFF2  += 15 * (TEMP + 1500) * (TEMP + 1500);
            SENS2 += 8  * (TEMP + 1500) * (TEMP + 1500);
        }
        TEMP -= T2; OFF -= OFF2; SENS -= SENS2;
    }
    *T_out = TEMP;
    *P_out = tr((tr(D1 * SENS / 2097152.0) - OFF) / 32768.0);  /* 2^21, 2^15 */
}

int main(int argc, char **argv)
{
    int dump = argc > 1 && strcmp(argv[1], "--dump") == 0;

    /* 1. MS5607-02BA03 datasheet worked example: 20.00 °C, 1100.02 mbar. */
    const uint16_t C[8] = { 0, 46372, 43981, 29059, 27842, 31553, 28165, 0 };
    int32_t T, P;
    ms5607_compensate(C, 6465444, 8077636, &T, &P);
    CHECK(T == 2000 && P == 110002, "datasheet example: TEMP %ld P %ld, want 2000 110002",
          (long)T, (long)P);
    printf("datasheet example: TEMP %ld (0.01 C)  P %ld Pa\n", (long)T, (long)P);

    /* 2. CRC-4. AN520's test words give 0xB. All-zero words give 0, which is
     *    why the probe also rejects zero coefficients.                       */
    const uint16_t an520[8] = { 0x3132, 0x3334, 0x3536, 0x3738,
                                0x3940, 0x4142, 0x4344, 0x4500 };
    uint8_t crc = ms5607_crc4(an520);
    CHECK(crc == 0xB, "AN520 CRC-4: got 0x%X, want 0xB", crc);
    printf("AN520 CRC-4: 0x%X\n", crc);
    const uint16_t zeros[8] = { 0 };
    CHECK(ms5607_crc4(zeros) == 0, "all-zero PROM CRC-4 should be 0");
    /* the CRC nibble itself must not feed the CRC */
    uint16_t w[8]; memcpy(w, an520, sizeof w);
    for (uint8_t n = 0; n < 16; n++) {
        w[7] = (uint16_t)((an520[7] & 0xFFF0) | n);
        CHECK(ms5607_crc4(w) == 0xB, "CRC-4 changed with the CRC nibble = %u", n);
    }

    /* 3. Sweep D2 across the part's range (-40..85 °C) and D1 across
     *    10..1200 mbar against the double-precision reference. Both branches
     *    of the second-order compensation are crossed.                      */
    int below20 = 0, belowm15 = 0, n = 0;
    double worst_t = 0, worst_p = 0;
    for (int32_t d2 = 6500000; d2 <= 9800000; d2 += 50000) {
        for (int32_t d1 = 2000000; d1 <= 12000000; d1 += 250000) {
            ms5607_compensate(C, (uint32_t)d1, (uint32_t)d2, &T, &P);
            double rt, rp;
            ref_compensate(C, d1, d2, &rt, &rp);
            double et = T - rt, ep = P - rp;
            if (et < 0) et = -et;
            if (ep < 0) ep = -ep;
            if (et > worst_t) worst_t = et;
            if (ep > worst_p) worst_p = ep;
            CHECK(et <= 1 && ep <= 1, "D1 %ld D2 %ld: int %ld %ld vs ref %.2f %.2f",
                  (long)d1, (long)d2, (long)T, (long)P, rt, rp);
            if (rt < 2000) below20++;
            if (rt < -1500) belowm15++;
            n++;
            if (dump) printf("DUMP %ld %ld %ld %ld\n", (long)d1, (long)d2, (long)T, (long)P);
        }
    }
    CHECK(below20 > 0 && belowm15 > 0, "sweep missed a second-order branch");
    printf("sweep: %d points, %d below 20 C, %d below -15 C; worst |int - ref| "
           "TEMP %.2f, P %.2f LSB\n", n, below20, belowm15, worst_t, worst_p);

    /* 4. SHT4x conversion: ends of the scale, the RH clamp, a mid value. */
    int16_t t; uint16_t rh;
    sht4x_convert(0, 0, &t, &rh);
    CHECK(t == -4500 && rh == 0, "SHT4x S=0: %d %u", t, rh);
    sht4x_convert(65535, 65535, &t, &rh);
    CHECK(t == 13000 && rh == 10000, "SHT4x S=65535: %d %u", t, rh);
    sht4x_convert(0x6666, 0x8000, &t, &rh);  /* 25.00 C; 56.50 %RH */
    CHECK(t == 2500 && rh == 5650, "SHT4x mid: %d %u, want 2500 5650", t, rh);
    sht4x_convert(0, 3145, &t, &rh);         /* -6 + 125*3145/65535 = -0.0013 % */
    CHECK(rh == 0, "SHT4x RH low clamp: %u", rh);
    sht4x_convert(0, 3146, &t, &rh);         /* just above 0 %RH */
    CHECK(rh == 0, "SHT4x RH 3146: %u", rh);
    sht4x_convert(0, 3200, &t, &rh);         /* 0.10 % */
    CHECK(rh == 10, "SHT4x RH 3200: %u, want 10", rh);
    printf("SHT4x conversion: ok\n");

    printf(fails ? "%d FAILED\n" : "all passed\n", fails);
    return fails != 0;
}
