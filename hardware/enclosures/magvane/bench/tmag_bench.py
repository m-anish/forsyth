"""TMAG5273 bench logger for the magnetic vane prototype. MicroPython, any board.

Copy to the board and use it from the REPL:

    mpremote connect <port> cp tmag_bench.py :tmag_bench.py
    mpremote connect <port> repl
    >>> import tmag_bench as t
    >>> t.info()            # is it there, which variant, which range
    >>> t.read()            # one reading, as a dict
    >>> t.log(1)            # CSV every second until Ctrl-C (capture with: mpremote ... > run.csv)
    >>> t.cal()             # turn the vane through the 16 lid ticks; prints the error table
    >>> t.sleep()           # park it asleep, then read the supply current on a meter

Every reading copies the production duty cycle: wake from sleep, convert once,
read, sleep again. Between readings the chip draws its sleep current (5 nA typ),
so a meter in series with VCC measures exactly what a leaf would pay.

Register map and timings: TI TMAG5273 datasheet SLYS045C, sections 5.7, 5.11,
6.5.2.3 and 8.1. Two things here are NOT confirmed from the datasheet text yet:
the X/Y/Z results are read as signed 16-bit, and the temperature constants in
temp_c(). The cross-check column (CORDIC angle against atan2 of X and Y) tests
the first on the first run.
"""
import math
import time

from machine import I2C, Pin

# ------------------------------------------------------------ set these ---
I2C_ID = 0
SDA = 4                  # Pico: GP4/GP5. ESP32: 21/22. Edit to suit.
SCL = 5
FREQ = 100_000
ADDR = 0x35              # TMAG5273A1 factory default
RANGE_80MT = True        # the 4 x 10 rod gives ~52 / 39 / 29 mT at 1.5 / 2.5 / 3.5 mm;
                         # False (40 mT, twice the resolution) only for the 3.5 mm carrier
CONV_AVG = 5             # 0..5 = 1x..32x averaging; 32x takes about 2.4 ms for X, Y, Z
INVERT = False           # set True if cal() says the sensor reads counter-clockwise
OFFSET_DEG = 0.0         # north offset; cal() prints the value to put here

# --------------------------------------------------------------- registers ---
DEVICE_CONFIG_1 = 0x00   # [7] CRC_EN [6:5] MAG_TEMPCO [4:2] CONV_AVG [1:0] I2C_RD
DEVICE_CONFIG_2 = 0x01   # [4] LP_LN [2] TRIGGER_MODE [1:0] OPERATING_MODE
SENSOR_CONFIG_1 = 0x02   # [7:4] MAG_CH_EN [3:0] SLEEPTIME
SENSOR_CONFIG_2 = 0x03   # [3:2] ANGLE_EN [1] X_Y_RANGE [0] Z_RANGE
T_CONFIG = 0x07          # [0] T_CH_EN
DEVICE_ID = 0x0D         # [1:0] VER: 1 = 40/80 mT part, 2 = 133/266 mT part
MANUFACTURER_ID_LSB = 0x0E   # 0x49
T_MSB_RESULT = 0x10      # T, X, Y, Z (2 bytes each), CONV_STATUS, ANGLE (2), MAGNITUDE
CONV_STATUS = 0x18       # [0] RESULT_STATUS
MODE_STANDBY, MODE_SLEEP, MODE_CONTINUOUS = 0, 1, 2

i2c = I2C(I2C_ID, sda=Pin(SDA), scl=Pin(SCL), freq=FREQ)
LSB_PER_MT = 410.0 if RANGE_80MT else 820.0      # datasheet 5.7, typical sensitivity


def _w(reg, val):
    i2c.writeto_mem(ADDR, reg, bytes([val]))


def _r(reg, n=1):
    return i2c.readfrom_mem(ADDR, reg, n)


def _s16(hi, lo):
    v = (hi << 8) | lo
    return v - 0x10000 if v & 0x8000 else v


def _wake():
    """In sleep the chip wakes on its address but does not ACK it (datasheet 5.11),
    then needs 50 us. Poke it, swallow the NACK, wait."""
    try:
        i2c.writeto(ADDR, b"")
    except OSError:
        pass
    time.sleep_us(200)


def setup():
    _wake()
    _w(DEVICE_CONFIG_1, (1 << 5) | (CONV_AVG << 2))      # NdFeB tempco, averaging, 3-byte reads
    _w(SENSOR_CONFIG_1, 0x7 << 4)                        # X, Y, Z
    _w(SENSOR_CONFIG_2, (1 << 2) | (0b11 if RANGE_80MT else 0))   # angle from X and Y
    _w(T_CONFIG, 1)
    _w(DEVICE_CONFIG_2, MODE_SLEEP)


def info():
    _wake()
    mid = _r(MANUFACTURER_ID_LSB, 2)
    ver = _r(DEVICE_ID)[0] & 0x3
    print("manufacturer id 0x%02X%02X (expect 0x5449)" % (mid[1], mid[0]))
    print("device id VER=%d (%s)" % (ver, {1: "40/80 mT: A1/B1/C1/D1",
                                          2: "133/266 mT: A2/B2/C2/D2"}.get(ver, "?")))
    print("address 0x%02X, range %s, %dx averaging" % (ADDR, "80 mT" if RANGE_80MT else "40 mT",
                                                     1 << CONV_AVG))
    _w(DEVICE_CONFIG_2, MODE_SLEEP)


def temp_c(raw):
    # datasheet 6.5.2.2 (CHECK): T = 25 + (TADC - 17508) / 60.1
    return 25.0 + (raw - 17508) / 60.1


def read():
    """One conversion, the way a leaf would do it: wake, measure once, sleep."""
    _wake()
    _w(DEVICE_CONFIG_2, MODE_CONTINUOUS)
    # one full conversion before trusting RESULT_STATUS, which may still hold the
    # last reading's flag: 70 us to start, 25 us per sample per channel (5.11)
    time.sleep_us(70 + 3 * 25 * (1 << CONV_AVG) + 500)
    t0 = time.ticks_ms()
    while not (_r(CONV_STATUS)[0] & 1):
        if time.ticks_diff(time.ticks_ms(), t0) > 50:
            raise OSError("no conversion within 50 ms")
        time.sleep_us(300)
    b = _r(T_MSB_RESULT, 12)
    _w(DEVICE_CONFIG_2, MODE_SLEEP)
    t = (b[0] << 8) | b[1]
    x = _s16(b[2], b[3]) / LSB_PER_MT
    y = _s16(b[4], b[5]) / LSB_PER_MT
    z = _s16(b[6], b[7]) / LSB_PER_MT
    cordic = (((b[9] << 8) | b[10]) & 0x1FFF) / 16.0     # 6.5.2.3: word / 16 degrees
    atan = math.degrees(math.atan2(y, x)) % 360.0
    return {"angle": vane(cordic), "cordic": cordic, "atan2": atan,
            "bx": x, "by": y, "bz": z, "bxy": math.sqrt(x * x + y * y),
            "mag_raw": b[11], "temp": temp_c(t)}


def vane(sensor_deg):
    """Sensor angle to compass degrees, with the calibration applied."""
    a = -sensor_deg if INVERT else sensor_deg
    return (a - OFFSET_DEG) % 360.0


def log(period_s=1.0, n=None):
    print("ms,angle,cordic,atan2,bx_mT,by_mT,bz_mT,bxy_mT,mag_raw,temp_C")
    k = 0
    while n is None or k < n:
        t0 = time.ticks_ms()
        r = read()
        print("%d,%.2f,%.2f,%.2f,%.3f,%.3f,%.3f,%.3f,%d,%.1f" % (
            t0, r["angle"], r["cordic"], r["atan2"], r["bx"], r["by"], r["bz"],
            r["bxy"], r["mag_raw"], r["temp"]))
        k += 1
        time.sleep_ms(max(0, int(period_s * 1000) - time.ticks_diff(time.ticks_ms(), t0)))


def _circ_mean(degs):
    s = sum(math.sin(math.radians(d)) for d in degs)
    c = sum(math.cos(math.radians(d)) for d in degs)
    return math.degrees(math.atan2(s, c)) % 360.0


def _wrap(d):
    return (d + 180.0) % 360.0 - 180.0


NAMES = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
         "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")


def cal(samples=16):
    """Turn the vane through the 16 lid ticks, clockwise from the north arrow.
    Prints the north offset, which way the sensor turns, and the residual error
    at each tick. Paste the two printed settings into the top of this file."""
    setup()
    raw, bxy = [], []
    for i, name in enumerate(NAMES):
        input("set the pointer on %-3s (%5.1f deg) and press Enter " % (name, i * 22.5))
        rs = [read() for _ in range(samples)]
        raw.append(_circ_mean([r["cordic"] for r in rs]))
        bxy.append(sum(r["bxy"] for r in rs) / samples)
    best = None
    for inv in (False, True):
        meas = [(-a if inv else a) % 360.0 for a in raw]
        off = _circ_mean([m - i * 22.5 for i, m in enumerate(meas)])
        err = [_wrap(m - off - i * 22.5) for i, m in enumerate(meas)]
        worst = max(abs(e) for e in err)
        if best is None or worst < best[0]:
            best = (worst, inv, off, err)
    worst, inv, off, err = best
    print("\nINVERT = %s\nOFFSET_DEG = %.2f\n" % (inv, off))
    print("tick  set     error   |B| mT")
    for i, name in enumerate(NAMES):
        print("%-4s %6.1f  %+6.2f  %6.2f" % (name, i * 22.5, err[i], bxy[i]))
    spread = (max(bxy) - min(bxy)) / (sum(bxy) / len(bxy)) * 100
    print("\nworst error %.2f deg, rms %.2f deg" % (worst, math.sqrt(sum(e * e for e in err) / 16)))
    print("|B| varies %.1f %% round the turn (on-axis wants it flat: a big swing means "
          "the magnet is off-centre)" % spread)


def sleep():
    setup()
    print("asleep; read the VCC current now")


setup()
