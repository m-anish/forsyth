# Proposal: a wind sensor with no moving parts for Forsyth stations

*STARSTUCKLAB · Forsyth · proposal dated 2026-12-01 · todo [#35](https://todo.starstucklab.com/#35)*

**Status: seeking a funder. Nothing is built or ordered.** The design is worked
out to the point where the first money goes to a bench test that answers the one
open question. If no one funds it, the reed cups and vane stay the production
wind kit and nothing is lost.

---

## Summary

Forsyth stations measure wind with spinning cups and a vane, like nearly every
cheap weather station. Moving parts are the station's main maintenance burden:
bearings stiffen, seize or ice up, and when they do they don't fail loudly. They
report wind that looks plausible and is wrong.

We propose an **ultrasonic wind sensor with no moving parts**. It times sound
pulses across the wind in both directions, and the difference gives speed and
direction. It plugs into the existing station like any other sensor, costs about
**$21.50 (≈ ₹1,900) per unit in parts**, and is designed to *say so* when it
can't measure, instead of guessing.

**The ask is staged.** Each stage is small and ends with a clear go / no-go:

| Stage | What it buys | Parts budget | Decides |
|---|---|---|---|
| **1. Bench proof** | All parts for the bench test and one working unit (an LCSC cart is ready) | **$92.20** with FedEx ($66.05 by Singapore Post) + Indian import duty | Is the signal strong enough, and does the printed frame leak sound? |
| **2. First unit** | Circuit board, printed head, firmware, calibration | ~$25 (PCBs + shipping, estimate) | Does a complete sensor read wind correctly against the cups? |
| **3. Field trial** | Three more units on live stations, side by side with the reed kit through a season | ~$95 (3 × $21.50 parts + PCBs + shipping, estimate) | Is it actually lower-maintenance in Himalayan weather? |

Parts and shipping for all three stages come to about **$190–215 plus import duty**,
depending on the shipping chosen.
Time and labour are not costed in this proposal; that is for the funder and
STARSTUCKLAB to agree.

## The problem

- **Moving parts wear out quietly.** A stiff cup bearing under-reads, and a
  sticky vane points the wrong way. Both produce numbers the network has no way
  to tell apart from real ones.
- **Stations are remote.** Every service visit to a ridge in Himachal costs a
  day. A sensor that doesn't need one is worth more than its parts.
- **Forsyth's forecasting depends on trustworthy trends from many cheap
  stations**, not perfect accuracy from a few. A sensor that is roughly right and
  honest about its failures fits that model. A precise one that is silently wrong doesn't.

## What we propose

A small module mounted where the wind kit is now. **Four sealed 40 kHz ultrasonic
transducers** point down at a 3D-printed reflector plate. Each pulse bounces
off the plate to the opposite transducer, along two crossed paths. Sound travels
faster with the wind than against it. Timing each path both ways gives the wind
along it, and the two paths together give speed and direction. As a bonus, the
same timing gives air temperature.

- **No moving parts.** Transducers face down, so rain runs off them.
- **Honest failure.** Ice, snow, water or insects on the head show up as weak
  or missing echoes. The sensor reports "blocked, no reading" rather than a number.
  It is **not heated**: a heater would drain a solar station's battery many times over.
- **Plugs into what exists.** It sits on the station's I2C sensor bus and runs
  from the same battery. The current wind kit stays untouched until the new
  sensor has proven itself beside it.
- **Good enough, not lab-grade.** The target is about ±0.3 m/s and ±10°, which
  matches how the network uses station data.

## Why we think it will work

- **The physics is decades old.** Commercial sonic anemometers work this way. They
  cost hundreds of dollars mainly because they're built for research accuracy and
  heated for ice, neither of which we need.
- **The hard part is done by chips built for it.** Texas Instruments' TDC1000 and
  TDC7200 exist for ultrasonic water and gas meters: they drive the transducers,
  amplify the echo, and time it to picoseconds, far finer than we need. TI has
  itself published a 3D-printed reflector anemometer using the same layout (app
  note SLAA969), though with a different chip.
- **We did the signal maths from the datasheets** (Appendix A §A4). With a
  typical sealed transducer, the received signal clears the chip's trigger level
  comfortably. In the worst case it falls short, but the shortfall is volume, not
  noise: even then the signal is about 30× above the electronics' noise, and one
  cheap amplifier stage closes the gap. That stage is already in the design.

## What's uncertain, and what Stage 1 settles

Honest numbers:

- Works with the TDC chips alone: **about 50%**.
- Works with the extra amplifier stage: **about 90%**.

The gap comes from one fact we can't get from a datasheet: the actual sensitivity
of the inexpensive sealed transducers available to us. Their makers don't publish it.

Stage 1 measures exactly that in an evening: two transducers, a printed plate, an
oscilloscope. The same session checks the second risk, sound travelling through
the printed frame instead of the air. If Stage 1 fails, the cost is the bench
parts and the project stops with a clear written answer.

Other risks (Appendix A §A5): the chips are imported TI parts, not stocked in
Indian shops; the transducers vary ±1 kHz from nominal (we buy eight and pair the
closest); and there are timing corner cases in gusts, which firmware rejects
rather than reports.

## What the funder gets

- At each stage, a written result: measurements, photos and the go / no-go call, whatever the outcome.
- If it reaches Stage 3, a field-tested sensor design with the circuit, printed
  parts and firmware documented the same way as Forsyth's other boards.
- Data: a season of side-by-side readings against the reed kit, which shows
  whether "no moving parts" really means less maintenance in this climate.

## Plan

1. **Stage 1, bench proof.** Order the cart (Appendix B). Measure received signal
   level, frame leakage and each transducer's resonance; check the plugs fit.
   **Go if** the signal is at least 0.5 mV (the amplifier is then required) and the
   frame leakage is controllable with soft TPU mounts.
2. **Stage 2, first unit.** Circuit board (JLC), printed head, firmware,
   zero-wind calibration in a still box, then a week beside the cups on the bench mast.
   **Go if** it tracks the cups within the target and flags blockages correctly.
3. **Stage 3, field trial.** Three units on live stations, side by side with the
   reed kit through a season, including monsoon and the first cold snaps.
   **Success** = fewer service visits and fewer bad wind readings than the cups.

---

# Appendix A — the engineering

### A1. Approaches considered

| | How it times | For | Against |
|---|---|---|---|
| **A. Station microcontroller does it all** | MCU pins drive the transducer; op-amp receive chain; on-chip comparator and timer (~100 ns steps) | Cheap; every part buyable in India | Hard firmware: sealed probes ring for a long time, and locking onto the wrong cycle of the 40 kHz wave gives a 25 µs timing error |
| **B. TI flow-meter front end** (proposed) | TDC1000 (drive, amplify, detect) + TDC7200 (55 ps timer); ATtiny over SPI | Built for this; checks several zero-crossings per shot | Import-only TI parts; ~$9.90/unit in chips |
| ~~Commercial RS485 sonic~~ | — | — | Draws 0.1–1 W continuously; a solar leaf can't afford it |
| ~~Facing transducer pairs~~ | — | — | Struts sit in the sound path; faces collect water |

B costs about ₹650 more per unit than A and removes the riskiest firmware
problem. A stays the fallback if import supply becomes a problem.

### A2. Head geometry

| Parameter | Value |
|---|---|
| Pair spacing (horizontal), each axis | 100 mm |
| Transducer height above reflector | 70 mm |
| Tilt from vertical, aimed at the bounce point | 35.5° |
| Sound path | 172 mm, 502 µs in still air |
| Wind signal | Δt ≈ 2·d·v/c² = **1.70 µs per m/s** |
| First Fresnel zone on the reflector | ~19 mm radius (×1.23 along the slant); plate must cover it |

Transducers sit in **TPU mounts**: sound in a printed PLA/PETG frame reaches the
receiver about 400 µs before the air signal. The reflector is gently domed or
sloped so water runs off it.

### A3. Electronics

```
VBAT ─┬─ XC6206P302 (3.0 V, 1 µA Iq) ── ATtiny3226 ── I2C slave → leaf bus
      │                                     │ SPI, CS×4, EN×2, LDO_EN
      └─ ME6211C30 (3.0 V, EN) ─ analog rail ─┬─ 10.24 MHz osc ─┬─ CLKIN  TDC1000 #1 ─ X-axis pair
                                              │                 ├─ CLOCK  TDC7200 #1
                                              │                 ├─ CLKIN  TDC1000 #2 ─ Y-axis pair
                                              │                 └─ CLOCK  TDC7200 #2
                                              └─ MCP6022 preamps (planned, see A4)
```

Facts from the datasheets that shaped it:

- **Clock = 10.24 MHz.** The TDC1000 divides only by powers of two (2…256), so 10.24 MHz ÷ 256 gives exactly 40.00 kHz. 8 MHz can't make 40 kHz.
- **One TDC7200 per TDC1000.** Each drives its own trigger, so the START/STOP lines never need combining. What a sleeping TDC1000 drives on those pins isn't documented.
- **The module regulates its own 3.0 V.** The TDC7200's limit is 3.6 V and the station's LiFePO4 cell floats near 3.63 V. The analog section sits on a switchable regulator.
- **The TDC7200's ENABLE needs a fast edge** (1–100 ns), so it comes from a GPIO, not the switched rail. Its VREG pin needs **1 µF** (0.4–2.7 µF; outside that range the part can be damaged).
- **At 40 kHz the TDC1000's input amplifier must run in resistive mode.** The transducer's own ~1–2 kΩ impedance then eats 5–8 dB of gain, which is the main reason the preamp stage is planned.
- Receive filter between PGAOUT and COMPIN: 1 k / 2.7 nF low-pass, 1.5 nF / 4.7 k to VCOM high-pass, giving roughly a 20–60 kHz band.
- ATtiny3226 (SOIC-20), the same family as the station's main board. It needs about 12 I/O, which rules out the 14-pin parts.
- USBLC6-2SC6 low-capacitance ESD protection on the cable (VBAT, SDA, SCL).
- **I2C address 0x2A proposed [verify]**. Already taken on the bus: 0x44, 0x76, 0x77, 0x70, 0x35.

**Measurement cycle.** Wake the analog rail. Per axis, time A→B and B→A
(15–20 pulses, 3–5 zero-crossings). Reject a pair if its crossings disagree, if
the timing is implausible for any air temperature, or if the signal is too weak.
Compute the vector and a sonic temperature, then sleep. Sample at ~1 Hz; keep the
mean, 3 s gust (WMO), direction, and good/rejected counts. The station reads one
register block per report: `STATUS` (valid · blocked · weak · rejects), speed,
gust, direction, sonic temperature, per-path signal levels.

**Power (estimate).** About 100 µC per sample. That's ~100 µA average at 1 Hz,
~35 µA at one sample every 3 s, and a few µA asleep. The reed vane's divider
alone draws ~223 µA today. At 1 Hz this is roughly even on power; the win is
maintenance.

### A4. Signal budget

From the TDC1000 datasheet (TX swing 0.32…VDD−0.32 V, gain 20–41 dB, lowest
threshold −35 mV, 2 nV/√Hz noise) and a sealed probe's published figures, over the
172 mm path with 1.3 dB/m air absorption:

| Case | At receiver | After 41 dB gain | vs −35 mV threshold |
|---|---|---|---|
| 5 V drive, 400EP18A-class probe (108 dB / −75 dB re 1 V/µbar) | 3.8 mVpk | 420 mV | +22 dB |
| 3.3 V drive, same probe, 3 dB extra loss | 1.8 mVpk | 200 mV | +15 dB |
| Pessimistic: 8 dB weaker probe, 8 dB extra loss | 0.18 mVpk | 20 mV | −5 dB |

Two later findings make it worse:
- The LCSC-stocked GU14095B publishes 100 dB / −74 dB, about 7 dB below the stand-in probe.
- Input-amplifier loading costs another 5–8 dB.

Noise is never the limit: even the pessimistic case is about 30 dB above it, and
timing jitter from noise is 0.003–0.06 m/s. That's why the fix is one gain stage
(MCP6022, ×10, high-impedance input).

### A5. Risks

1. Signal level with the actual probes (fixed by the preamp; measured in Stage 1).
2. Sound through the printed frame. The chip can ignore early arrivals; lingering ringing must be measured. TPU mounts are the plan.
3. Cycle picking in gusts. The probes ring up only ~11% per cycle, so small level changes move the trigger cycle. Handled by the multi-crossing check and rejection.
4. Transducer resonance spread (±1 kHz vs a fixed 40.00 kHz drive). Buy 8, pair the closest.
5. Zero-wind offset between directions. Still-box calibration and matched traces.
6. TI parts are import-only in India.
7. The TX pin's state during receive isn't stated in the datasheet. **[verify]**

### A6. Stage 1 bench procedure

1. Two GF1612 probes 70 mm above a flat printed plate, aimed at the bounce point. 5 V, 40 kHz, 15-cycle burst from any MCU pin pair; scope the receiver. ≥ 1.5 mV means the TDC1000 alone may do; < 0.5 mV means the preamp is required. Repeat with the GU14095B, whose datasheet gives dB figures to anchor against.
2. Same setup, probes in a printed holder, air path blocked with foam. Whatever still arrives is coming through the plastic.
3. Sweep 38–42 kHz per probe, record each peak, pair the closest.
4. Check that the GF1612's 2.0 mm plug mates with JST PH.

---

# Appendix B — Stage 1 cart and costs

**LCSC cart "Forsyth ultrasonic wind"**, in Anish's LCSC account, built 2026-12-01,
**not ordered**. It covers the bench test and one working unit, with spares where
a fine-pitch chip could be lost to soldering. Unit prices are LCSC's on 2026-12-01;
every line was in stock.

| # | LCSC | Part | Qty | Unit $ | Ext $ | Role |
|---|---|---|---|---|---|---|
| 1 | C2653154 | TDC1000PWR (TSSOP-28) | 4 | 3.4468 | 13.79 | AFE, 2 + 2 spares |
| 2 | C2653139 | TDC7200PWR (TSSOP-14) | 4 | 1.5184 | 6.07 | timer, 2 + 2 spares |
| 3 | C3234894 | ATTINY3226-SF (SOIC-20) | 5 | 2.1516 | 10.76 | MCU + spares |
| 4 | C57639 | MCP6022T-I/SN | 3 | 1.0329 | 3.10 | preamp, 2 + 1 spare |
| 5 | C21547465 | SX2M10.240M20F30TNN 10.24 MHz CMOS (2520) | 3 | 0.4279 | 1.28 | clock |
| 6 | C403651 | ME6211C30M5G-N | 10 | 0.0614 | 0.61 | switched analog 3.0 V |
| 7 | C5148691 | XC6206P302MR | 50 | 0.0206 | 1.03 | always-on MCU 3.0 V |
| 8 | C7519 | USBLC6-2SC6 | 5 | 0.1537 | 0.77 | cable ESD (free sample) |
| 9 | C55497205 | INGHAi GF1612-40K1L50M2.0T | 8 | 1.4651 | 11.72 | **transducers**: sealed 16×12 mm, 60°×60°, 1800 pF, 50 mm leads + 2.0 mm plug |
| 10 | C242186 | INGHAi GU14095B-40TR | 2 | 1.546 | 3.09 | bench reference (publishes dB figures) |
| 11 | C131337 | JST B2B-PH-K-S | 20 | 0.0317 | 0.63 | transducer plugs (free sample) |
| 12 | C144395 | JST B4B-XH-A | 10 | 0.0505 | 0.51 | station bus connector (free sample) |
| 13 | C49678 | 100 nF X7R 0805 | 60 | 0.0139 | 0.83 | decoupling |
| 14 | C24123 | 1 µF X7R 0805 | 60 | 0.0146 | 0.88 | VCOM, VREG, regulators |
| 15 | C15850 | 10 µF X5R 0805 | 20 | 0.0306 | 0.61 | bulk |
| 16 | C303916 | 1.5 nF C0G 0805 | 10 | 0.0427 | 0.43 | receive filter |
| 17 | C967587 | 2.7 nF C0G 0805 | 20 | 0.0255 | 0.51 | receive filter |
| 18 | C2297 | green LED 0805 | 50 | 0.0166 | 0.83 | status |
| 19 | C17634 | 33 Ω 0805 | 100 | 0.0056 | 0.56 | SPI / clock series |
| 20 | C17557 | 220 Ω 0805 | 100 | 0.0033 | 0.33 | amplifier input option |
| 21 | C17710 | 470 Ω 0805 | 100 | 0.0049 | 0.49 | amplifier input option |
| 22 | C17513 | 1 kΩ 0805 | 100 | 0.0028 | 0.28 | filter, preamp, LED |
| 23 | C17673 | 4.7 kΩ 0805 | 100 | 0.0024 | 0.24 | filter |
| 24 | C17414 | 10 kΩ 0805 | 100 | 0.0032 | 0.32 | preamp gain |
| 25 | C149504 | 100 kΩ 0805 | 100 | 0.0035 | 0.35 | enable pull-downs |
| | | **Merchandise** | | | **60.02** | |
| | | Free samples (lines 8, 11, 12) | | | −1.91 | |
| | | FedEx International Priority to Bir | | | 34.09 | 3–7 business days |
| | | **Stage 1 total** | | | **92.20** | + Indian import duty, not quoted |

Shipping options LCSC quoted at checkout (2026-12-01, estimated weight 1 kg):

| Carrier | USD | Business days |
|---|---|---|
| Singapore Post | 7.94 | 20–35 |
| Belgium Post | 12.64 | 25–40 |
| **FedEx International Priority** (budgeted) | **34.09** | 3–7 |
| FedEx International Economy | 64.83 | 4–8 |
| DHL Express | 86.02 | 3–7 |
| UPS | 90.00 | 3–7 |

Singapore Post brings Stage 1 to **$66.05** if a month's wait is fine.

**Per-unit parts cost** once proven (one unit, no spares or minimum quantities):

| Group | $ |
|---|---|
| 2× TDC1000 + 2× TDC7200 | 9.93 |
| ATtiny3226-SF | 2.15 |
| 2× MCP6022 | 2.07 |
| oscillator, 2 regulators, ESD | 0.66 |
| 4× GF1612 transducers | 5.86 |
| connectors + passives | ~0.8 |
| **Total** | **≈ 21.50 (≈ ₹1,900 at ₹88/$)** |
| PCB (JLC, 2-layer) | ~$0.5–1 per board + shipping |
| printed head (PETG body, TPU mounts) | filament |

### Left open for whoever builds it

- I2C address and exact register map.
- Amplifier input resistor and preamp gain (after Stage 1, step 1).
- Burst length and listening window (after Stage 1, step 2).
- Reflector shape and plate size (at least 2× the Fresnel zone).
- Whether the two TDC1000s can share one ENABLE line (likely; saves a pin).
- Sample rate vs power.
- Board letter: none allocated (A, B and D are taken; C is the sky camera).

### Sources

- TI TDC1000 datasheet SNAS648C (Feb 2023) and TDC7200 datasheet.
- TI SLAA969, *High-Resolution Anemometers* (printed reflector fixture).
- TI SNIU023, TDC1000-C2000EVM user guide (reference BOM).
- APC/Pro-Wave 400EP18A datasheet (sealed-probe figures used in A4).
- INGHAi GU14095B-40TR and GF1612-40K1L50M2.0T datasheets (LCSC C242186, C55497205).
