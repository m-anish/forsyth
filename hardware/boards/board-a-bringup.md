# Board A rev0: assembly and bring-up

The bench procedure for building more Board A rev0 boards (core: charger, MCU, gated 5 V rails, radio) and bringing them up to a leaf reporting through the coordinator. The design sheet, [board-a-core.md](board-a-core.md), stays the source of truth for nets and values; the leaf firmware's [README](../../firmware/leaf/README.md) and [BRINGUP.md](../../firmware/BRINGUP.md) hold the radio ladder and the war stories this guide leans on. Print one copy per board, tick each box, write measured values into the boxes, and sign off each section.

**How to read it.** A square box means do it and tick it. A wide box is for a value you measure, with its unit after it and the expected value beside it. A `verify` tag means check this against a datasheet or the part before trusting it. Nothing relies on colour: the figures name every part, and probe points are black labels.

**The design is proven.** The first rev0 board has run the full leaf to coordinator to cloud round trip since 2026-08-05. So this guide checks the *assembly*: bridges, swapped values, reversed parts, a dead joint. It doesn't re-prove the charger's MPPT or the boost design. Values marked "as on board 1" have no reference number: board 1 sets it, and the other three should match.

**How it goes together.** The top side is reflowed with solder paste on a hot plate too small for the whole board, so it goes on as a **left zone** and a **right zone**, split by a line between U1 and R15 that no part straddles. Then the two back-side caps and the through-hole parts go on by iron. The E220 goes on last, by iron, after its 5 V rail has measured right: a wrong feedback resistor would otherwise put the wrong voltage on the most expensive part. Do each pass on all four boards before the next. The [solder sheet](board-a-solder-sheet.pdf) tracks every part for all four boards in the same passes.

| Section | Pass | What |
|---|---|---|
| 1 | Left zone, hot plate | charger, MCU, the AQI boost, LEDs: 38 parts |
| 2 | Right zone, hot plate | the radio boost and its bulk cap, the rain and wind filters: 19 parts |
| 3 | Back side and through-hole, iron | C4, C9, connectors, button; then the short checks |
| 4 | Power-up | program, fuses, both 5 V rails, charger, pulse inputs |
| 5 | Radio, iron | E220, production firmware, first packets |
| 6 | System test | readings, PMS rail, sleep floor, overnight |

## 0. Before you start

![fig:board-map](Board A rev0 from the component side, drawn from the gerbers JLC made it from, with every part placed from the pick-and-place file and tinted by its pass. The dashed line splits the two hot-plate zones. Black dots mark pin 1 on the ICs and transistors.)

![fig:pass-legend](Pass tints used in the figures and on the solder sheet.)

### 0.1 Hot plate and paste

- [ ] **Plate area.** The left zone's pads span about 48 x 29 mm and the right zone's about 41 x 30 mm (with the Qwiic; 36 mm without). With a few mm of margin all round, the plate needs a flat area of at least **about 56 x 38 mm**. Plate's usable area: [[mm | ]]
- [ ] **Paste:** [[ | type and alloy]] Melting point: [[°C | 183 for Sn63/Pb37; about 217 for SAC305]] Its datasheet profile is the one to follow. Keep it refrigerated and let it reach room temperature before opening.
- [ ] **Applying it:** a stencil if you have one, otherwise a syringe with a fine tip. Small dots on the 0805s, a thin line along each row of IC pads.
- [ ] **A support for the overhang:** a strip of wood, PCB offcut or a book, the same height as the plate surface, beside the plate but not touching it. The zone that is off the plate rests on it so the board sits level and nothing slides.
- [ ] Tweezers, loupe or microscope, flux, wick, an iron with a fine tip, IPA and a brush, something soft to lay a populated board face-down on.

### 0.2 Firmware and tools

The leaf firmware lives in `firmware/leaf`; every command below runs there, with the AVR toolchain on PATH (see the Makefile header; on this Mac, `PATH="$HOME/.platformio/packages/toolchain-atmelavr/bin:$PATH"`).

- [ ] `pymcuprog` is installed, and `make clean && make` builds on `main`. Commit: [[ | short hash]]
- [ ] **Always `make clean` before a build.** `make flash` alone flashes whatever is in `build/`, so a board can look flashed while still running the last diag build.
- [ ] The coordinator is on the bench and running, with `mpremote` to hand.
- [ ] Multimeter with a µA range and diode test; bench supply with a current limit (1 A or more); USB-serial dongle with its switch on **3V3**; a LiFePO4 18650 in its holder with the PCM strip, on a BATTERY pigtail, part charged: [[V | 3.2 to 3.4 V]]

> **Stop:** never power a Board A from the dongle's 3V3 pin, or from a supply at a tight current limit, once the radio is fitted. It folds under the E220's transmit surge and the leaf reset-loops (a repeating 2-blink). That is this project's recurring failure, hit with three different supplies. Power from the cell; take only UPDI and GND from the dongle.

> **Note:** label the battery and solar leads before anything is plugged in. Both are 2-pin and side by side; a swap puts panel voltage (about 7.2 V open circuit) on VBAT, above the ATtiny's 5.5 V maximum.

### 0.3 Connector pinouts

From the PCB netlist. Pin 1 is marked on the silk; the silk also names each pin.

| Connector | Pin 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| BATTERY (3.81 mm) | VBAT (+) | GND (−) | | | |
| SOLAR, CN4 (XH-2) | VSOL (+) | GND (−) | | | |
| UPDI (XH-3) | UPDI, via R11 1 k | GND | VBAT | | |
| BOARD-B (XH-5) | VBAT | GND | SDA | SCL | AS3935 IRQ |
| WIND (XH-5) | VBAT (vane top) | GND | vane, via R17 | anemometer, via R16 | GND (shield) |
| RAIN (XH-3) | rain, via R15 | GND | GND (shield) | | |
| AQI/PMSx003 (XH-4) | 5V_AQI | GND | UART TX, via R7 | UART RX, via R2 | |

**UPDI wiring.** Dongle TX and RX tied together at the dongle, to UPDI pin 1; dongle GND to pin 2; pin 3 unconnected (the board runs from its own cell). R11 on the board is the series resistor the scheme needs.

### 0.4 Bare board

- [ ] No scratches through the mask, no lifted pads; pads flat and clean (wipe with IPA if handled).
- [ ] VBAT to GND at the BATTERY pads, and VSOL to GND at the SOLAR pads: [[ | open]]
- [ ] Board ID written on the silk: [[ ]] STATION_ID it will get (§5.2): [[ ]]

[[sign]]

## 1. Left zone, hot plate

![fig:zone-left](Pass 1: the left-zone parts, tinted and outlined in bold. The dashed frame is the area that must sit flat on the plate; the right zone hangs off the plate's edge onto the support.)

### 1.1 Paste and place

1. [ ] Paste **only the left-zone pads**: everything left of the line between U1 and R15 (Figure 3). The right zone stays bare until §2.
2. [ ] Place in the solder sheet's order, finest first: U4, U6, U1, then Q1 to Q3, the 0805s, the LEDs, the 1206s, D1 to D3, L7 and L3, C11 and C14 last.
3. [ ] Pin 1 on U4, U6 and U1 to the silk dot. Q1, Q2: AO3407 or a substitute from board-a-core.md such as CJ2307; go by the reel label, as markings differ. Q3: the 2N7002.
4. [ ] Polarity: D1, D2, D3 bands to the silk; C11, C14 dark band to the minus mark. LED1 to LED3: cathode on the **lower pad**, whose outline has cut corners (pin 1, nearer the connectors). Find it by diode test: it glows with the black lead on the cathode. The green mark isn't confirmed for this part.
5. [ ] R8 (0.24 Ω) and C16 (220 nF) went where they belong: they look like their neighbours.

### 1.2 Reflow

1. [ ] Board on the plate with the whole dashed frame on the plate's flat area; the right zone resting level on the support, not on the plate.
2. [ ] Follow the paste's profile. As a guide: preheat about 150 °C for 60 to 90 s, raise until the whole zone's paste is molten and shiny, hold 20 to 30 s, switch off. Watch the paste, not the plate's display.
3. [ ] Let it cool on the plate or slide it onto a heat-proof surface **without** jolting it. Nothing moves until the solder has set.
4. [ ] What worked, for the next three boards. Plate setting: [[°C | ]] Time above melt: [[s | ]]

### 1.3 Inspect

- [ ] U4 (SOT-563, 0.5 mm pitch), U6 and U1 under the loupe: no bridges. Wick any bridge with flux and the iron.
- [ ] Nothing tombstoned, skewed or bulged; every joint shiny. Grey, grainy paste near the frame's edge stayed too cool: touch it up by iron.

[[sign]]

## 2. Right zone, hot plate

![fig:zone-right](Pass 2: the right-zone parts in bold, the left zone in grey. Slide the board so this frame is on the plate and the left zone hangs off onto the support.)

### 2.1 Paste and place

1. [ ] With the board cool, paste the **right-zone pads**.
2. [ ] Place finest first: U3, then the 0805s, C2 and C3, D4 to D6, L6, C5 last. QWIIC only if its plastic is rated for reflow; otherwise it goes on by iron in §3.
3. [ ] Pin 1 on U3 to the silk dot. D4 to D6 bands to the silk. C5's dark band to the minus mark.

### 2.2 Reflow

1. [ ] Slide the board so the right-zone frame is on the plate and the left zone rests on the support.
2. [ ] Same profile as §1.2. U1, C1, C7 and C8 sit within a millimetre or so of the line and will remelt: that's fine, as long as the board doesn't move until it has cooled.
3. [ ] Cool without jolting.

> **Note:** with a whole-board stencil you can paste and place both zones at once, reflow the left, slide gently, then reflow the right. The risk is knocking the unreflowed right-zone parts as you slide; paste is tacky, but not glue.

### 2.3 Inspect

- [ ] U3 under the loupe: no bridges between its six pins.
- [ ] No tombstoned or skewed parts; the left-zone parts by the line haven't shifted.
- [ ] Nothing on the back of the board yet: it has to lie flat on the plate.

[[sign]]

## 3. Back side and through-hole, iron

From here on the board never goes back on the hot plate: C4 and C9 would face it. Rework by iron or hot air.

![fig:iron-top](Pass 3 on the top: the connectors and the button, in bold. U2's footprint stays empty until §5.)

![fig:iron-back](Pass 3 on the back, turned over left to right: C4 and C9, the boost input caps under U3 and U4. BT1's holder footprint stays empty.)

### 3.1 Fit

1. [ ] Board face-down on something soft. C4 and C9 (10 µF 1206) by iron.
2. [ ] Through-hole, from the top: BATTERY, SOLAR (CN4), BOARD-B, AQI, RAIN, WIND, UPDI, RST. Solder one pin, check the part is flat and square to the edge, then the rest. Not U2.
3. [ ] QWIIC by iron if it wasn't reflowed and you use it.
4. [ ] Wash off the paste flux with IPA and a brush if it's not a no-clean paste; let it dry fully.

### 3.2 Short checks

Meter on ohms, black lead on GND. A reading that climbs is caps charging; a steady low one is a fault.

| Done | Between | Reading | Fault if |
|---|---|---|---|
| [ ] | VBAT and GND (BATTERY pads) | [[ | climbs; no steady low reading]] | low: a bridge at U1, U3, U4, U6 or a cap |
| [ ] | VSOL and GND (SOLAR pads) | [[ | no steady low reading]] | low: D3 reversed or shorted |
| [ ] | **VSOL and VBAT** | [[ | no low reading]] | low: a bridge that would put the panel on VBAT. Find it before any power |
| [ ] | 5V_RADIO and GND (across C5) | [[k | climbs toward about 830 k (R3 + R4)]] | low: C2, C3, C5, C6 or U3 |
| [ ] | 5V_AQI and GND (across C7) | [[k | climbs toward about 830 k (R5 + R6)]] | low: C7, C8 or U4 |
| [ ] | 5V_RADIO and VBAT | [[ | no low reading]] | low: U3's output bridged to its input |
| [ ] | UPDI pin 1 and U1 pin 16 | [[k | 1 k (R11)]] | open: R11 or a U1 joint |
| [ ] | RAIN 1, WIND 3, WIND 4 to U1 pins 3, 4, 2 | [[k | 1 k each (R15, R17, R16)]] | open |
| [ ] | BOARD-B 3, 4, 5 to U1 pins 10, 11, 12 | [[Ω | 0 each]] | open |

[[sign]]

## 4. Power-up

Everything but the radio is on the board. These checks find assembly faults while the E220 is still safely in its bag.

![fig:probes](Where to probe. VIN is across C11, VBAT across C14, ICHG across R8 (charge current = mV / 0.24), VSENSE across C20, 5V_RADIO across C5, 5V_AQI across C7.)

### 4.1 First power

1. [ ] Cell on BATTERY with the meter in series on mA. Current from a blank chip: [[mA | a few mA at most]]
2. [ ] VBAT across C14: [[V | the cell's voltage]]
3. [ ] Nothing warm (finger on U1, U3, U4, U6).

### 4.2 Program and fuses

1. [ ] Wire UPDI as in §0.3, and ping:

```
pymcuprog ping -t uart -u /dev/tty.usbserial-XXXX -d attiny3226
```

2. [ ] It answers with the device ID: [[ | 1E 95 27]] **[verify against the ATtiny3226 signature]** The dongle drops off USB and comes back about 8 s later now and then: retry before suspecting the board.
3. [ ] **Set BODCFG to 0x24** (brown-out at 2.15 V, active mode only). It isn't the factory default, and without it a rail sagging under a transmit hangs the part with no trace.

```
pymcuprog write -t uart -u /dev/tty.usbserial-XXXX -d attiny3226 -m fuses -o 1 -l 0x24
pymcuprog read -t uart -u /dev/tty.usbserial-XXXX -d attiny3226 -m fuses
```

4. [ ] The fuse row reads: [[ | 00 24 7E FF FF F6 FF 00 00]] (OSCCFG `0x7E` is right: only bits 1:0 matter.)

### 4.3 Pulse build: LED, battery sense, rails off, inputs

1. [ ] Flash the pulse diag build:

```
make clean && make DIAG_PULSE=1 && make flash PORT=/dev/tty.usbserial-XXXX
```

2. [ ] **Three fast blinks** on LED1 at power-up. Two would mean the production build; none, the wrong build or LED1 reversed.
3. [ ] VSENSE across C20: [[V | 0.248 x VBAT]] VBAT: [[V | ]] Ratio: [[ | 0.245 to 0.251]]
4. [ ] Both boosts are off in this build. 5V_RADIO across C5: [[V | 0.00 V]] 5V_AQI across C7: [[V | 0.00 V]]
5. [ ] Cell current: [[mA | as on board 1]]
6. [ ] Rain gauge on RAIN: ten hand tips give ten **long** blinks: [[ | 10]]
7. [ ] Anemometer on WIND: turning the cups slowly by hand gives **short** blinks. Per ten turns: [[ | as on board 1]] Hand speed only: the blinks block, so a fast spin loses blinks to the LED, not the counter.

### 4.4 Radio rail

1. [ ] Flash the boost diag build, which holds the radio boost on:

```
make clean && make DIAG_BOOST=1 && make flash PORT=/dev/tty.usbserial-XXXX
```

2. [ ] LED1 gives a slow 1 Hz heartbeat.
3. [ ] 5V_RADIO across C5: [[V | 4.95 V; 4.90 to 5.05]] This is the number that clears the E220 to go on.
4. [ ] 5V_AQI across C7: [[V | 0.00 V]] Only the radio rail is on. 5V_AQI is proven under load with the PMS in §6.3.

### 4.5 Charger

1. [ ] Bench supply at **6.0 V, 0.6 A limit**, off, on SOLAR with + to pin 1. The cell stays on BATTERY: it holds VBAT, so a hidden fault drags the supply into its limit instead of lifting VBAT.
2. [ ] Switch on. CHRG (LED3) lights; DONE (LED2) dark.
3. [ ] VIN across C11: [[V | within 0.1 V of the supply]]
4. [ ] ICHG across R8: [[mV | up to 120 mV (0.5 A); less as the cell nears full]] VBAT: [[V | rising slowly, never above 3.67 V]]
5. [ ] Supply off: CHRG goes dark.

[[sign]]

## 5. Radio, iron

![fig:radio](Pass 4: the E220 module, in bold. Everything else is fitted.)

> **Stop:** from here on power the board from the cell, or a supply at about 3.3 V with at least a 1 A limit.

### 5.1 Fit

- [ ] §4.4 read 4.90 to 5.05 V on this board.
- [ ] Module variant: [[ | T22D or T30D]] The leaf's `LORA_TX_POWER_DBM 22` already means full power on either; never "correct" it to 30, which falls through to minimum power.
- [ ] Seat U2 fully, solder two opposite corner pins, check it sits flat, then the rest.
- [ ] Antenna fitted. Never transmit without it.

### 5.2 Production firmware

Each leaf needs its own STATION_ID (1 to 255): it is the E220's address and the leaf's identity in every packet. 1 is leaf-01, already in service.

1. [ ] STATION_ID: [[ ]] It is in the coordinator's `STATIONS` table (`firmware/coordinator/src/config.py`) and registered on the cloud. An unknown unit_id is logged and dropped.
2. [ ] Flash production firmware with that ID:

```
make clean && make STATION_ID=N && make flash PORT=/dev/tty.usbserial-XXXX
```

3. [ ] Two blinks at boot. The coordinator logs a STATUS packet: [[ | rx leaf-0N STATUS fw=… reset=… boots=…]]
4. [ ] The first boot writes the E220's NVRAM. Hold the button more than 5 s for a hard reset; the second STATUS shows `nvram_ok=1`.

**If the coordinator hears nothing,** step down the radio ladder (firmware/BRINGUP.md): `make DIAG_LORARX=1` should give a slow heartbeat and a long flash per packet from `diag/coord_tx.py` on the coordinator (5-blink groups: the module can't be reached; 3-blink: config mismatch). Then `make DIAG_LORATXC=1` with `diag/coord_rx.py` adds the transmit surge. Receive works but transmit resets the leaf: the supply is folding.

[[sign]]

## 6. System test

### 6.1 Readings

With Board B, the wind kit and the rain gauge plugged in before boot (Board B per [board-b-bringup.md](board-b-bringup.md) §4.4):

- [ ] `batt_v` in the READING: [[V | within 30 mV of the meter on the cell]]
- [ ] Temperature, RH and pressure present; `FLP_F_I2C_FAULT` clear.
- [ ] `vane_adc` changes as the vane turns: W about 247, E about 3619 (firmware README). The vane's pulldown lives in the wind harness ([board-d-wind.md](board-d-wind.md) §1a).
- [ ] `rain_tips` advances by exactly the number of hand tips inside one report interval.

### 6.2 Button

- [ ] A short press blinks LED1 and sends a report.
- [ ] A 3 to 5 s hold gives safe mode: 5 blinks, 30 s reports for 10 minutes.

### 6.3 The PMS rail

- [ ] PMS7003 on AQI. Between runs, 5V_AQI across C7: [[V | 0 V]]
- [ ] During a run (every Nth report, or in safe mode): [[V | 4.9 V or more]] The fan spins and the next reading carries PM values.
- [ ] The radio still transmits after a PMS run (the two share the UART).

### 6.4 Sleep floor (optional)

1. [ ] Flash `make clean && make DIAG_IDLE=1`, which never turns a boost on, so the meter can stay on µA.
2. [ ] Meter on µA in series with the cell; don't move the vane (its divider alone is 26 to 403 µA by heading). Sleep current: [[µA | about 80 to 100 µA with Board B and the AS3935, plus the vane's share]]
3. [ ] Reflash production firmware with this board's STATION_ID (§5.2 step 2).

### 6.5 Overnight

- [ ] Left on its cell overnight, reporting. Next morning `boots` hasn't moved and `reset` is still the first power-on (`0x01`). A `0x02` is a brown-out: see Troubleshooting.

[[sign]]

## Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| Bridges on U3 or U4 | too much paste on the 0.5 mm pads | flux and wick; next board, a thinner line |
| A passive stood on one end (tombstone) | uneven paste, or one pad heating faster | reflow that part with the iron; even dots |
| Grey, grainy joints near the frame edge | that end of the zone stayed too cool | more of the zone on the plate; touch up by iron |
| Left-zone parts shifted during pass 2 | board moved while the line remelted | reflow and reseat by iron |
| Electrolytic bulged | too hot or too long on the plate | replace; shorter time above melt |
| Low reading VSOL to VBAT | a bridge on U6, Q2, D1, L3 or R8 | loupe on that chain before any power |
| Ping fails | dongle TX and RX not tied; no common GND; board unpowered; adapter flapping | §0.3 wiring; cell on; retry after the dongle re-enumerates |
| Ping works, flashing fails | a stale `build/`; adapter flapping | `make clean`; retry |
| No blinks after flashing | LED1 reversed (cathode belongs on the lower, cut-corner pad); wrong build on the chip | LED1 diode test; `make clean` and reflash |
| VSENSE ratio off | R10 and R13 swapped or wrong values | 1 M on top, 330 k below |
| A 5 V rail live in DIAG_PULSE | EN line not held low; U3 or U4 joint | the build on the chip; U3, U4 pins |
| 5V_RADIO wrong in DIAG_BOOST | R3 and R4 swapped or wrong; L6 or U3 joint | 732 k on top, 100 k below; 1 µH at L6 |
| CHRG never lights | Q1 or the LED reversed; MPPT held low | VIN across C11; Q3, R19; LED3 diode test |
| CHRG lights, no charge current | R8 or L3 joint; D1 reversed | voltage at both ends of R8; D1's band |
| Repeating 2-blink | reset loop: the supply folding (dongle 3V3, current limit, weak cell) | power from the cell or a 1 A+ supply |
| 5-blink groups in DIAG_LORARX | `radio_on()` can't reach the module | 5V_RADIO during boot; U2 joints; AUX |
| 3-blink groups in DIAG_LORARX | config echo mismatch | R7 and R2 joints; firmware/BRINGUP.md |
| Coordinator hears nothing | channel, mode or crypt mismatch; no antenna; ID not in `STATIONS` | firmware/BRINGUP.md production config; §5.2 |
| `reset=0x02` in STATUS | brown-out: the rail sagged under a transmit | cell state; C5; supply |
| Button does nothing, then recovers | cell under 2.8 V and hibernating; or resets | `batt_v`; `reset` and `boots` (firmware/BRINGUP.md) |
| One rain tip gives two counts | the bucket rocks the magnet past the reed twice | raise `RAIN_DEBOUNCE_MS` |
| No rain or wind blinks | reed, harness, R15 to R17 or a connector joint | §3.2; the harness |
| Sleep current in the mA | AS3935 IRQ floating with no Board B; a boost stuck on | Board B in before boot; 5 V rails at 0 V |
