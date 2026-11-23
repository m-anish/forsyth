# Coordinator carrier: solder, bring-up and test

> **Not ordered yet.** Written 2026-11-22 against the design at commit `7350cfe`. There are
> no Gerbers in `../fab/` and no CAD export in `../cad/`. The reference sheet's "to do before
> ordering" list is still open: the TPS61023 module pinout, the DS3231 pin order, the
> Core1262 row spacing and the EG800AK holes. Re-read this guide against the ordered revision
> when the boards arrive.

Design of record: [coordinator-board.md](coordinator-board.md). Designators, values and board
positions come from the EasyEDA project `forsyth-coordinator` (BOM and PCB part list, read
2026-11-22).

The printable copy is `coordinator-bringup.pdf`, built from this file. Rebuild it after
editing:

```bash
python3 hardware/boards/guides/coordinator_figs.py && uv run -q --with markdown hardware/boards/guides/guidepdf.py hardware/boards/coordinator-bringup.md
```

How to use the printout:

- Work through the sections in order. They follow the bench, so each stage is: solder, test,
  sign off. Don't start a stage until the previous one is signed off.
- Tick each box as you do the step.
- Write every reading in its blank. The tag beside the blank gives the expected range.
  A dashed tag, "first board: record it", means nobody has measured it yet. Your number from
  the first board becomes the expected value for the next one.
- **The board has no test points** (the sheet's §4 lists them, but the layout has none).
  Each reading names the part to put the probe on. The black probe goes on GND, which is
  U3's − screw unless the text says otherwise.
- Voltages in V, currents in mA, lengths in mm.

## 0. Before you start: what the firmware doesn't do on this board yet

The firmware was written for the DevKitC on perfboard. It runs on this carrier (the GPIO map
is the same), but five things differ, and two of them change this bring-up.

1. **Nothing drives `LORA_PWR` (GPIO7).** The E220 sits behind Q2, which is off at boot. Stock
   firmware never powers the radio, so the probe fails and the box drops into bench mode.
   §8 gives a `boot.py` stopgap. The real fix is a `pwr` pin in `config.LORA_PINS`, which
   `E220()` would turn on after driving M0/M1.
2. **There is no LTE support in firmware.** `net.py` knows WiFi and Ethernet only. §6 brings
   the LTE module up with AT commands from the REPL, up to a TCP connection to the broker port
   over LTE. Sending readings over LTE needs new firmware.
3. **There is no WS2812 on this board.** GPIO48 is unconnected on the bare module, so the
   firmware README's status LED has nothing to show on. Writing to the pin is harmless. The
   box's face is `http://forsyth.local/`, plus the OLED if fitted.
4. `config.py` has no pins for W5500 RST (GPIO16), the two sense dividers (GPIO4/5), the LTE
   pins or the Core1262 (the sheet's §5 item 3).
5. **Don't run `diag/cfg_loop.py` or `diag/probe_both.py` on this board.** They drive a second
   E220 on GPIO4–7, which here are the sense dividers and `LORA_PWR`. `coord_rx.py`,
   `coord_tx.py`, `listen_default.py` and `scan_main.py` use the right pins, but they need
   GPIO7 high first (§5).

- [ ] I've read the five points above

## 1. The plan, tools and settings

![The power tree. Solid lines are always on; dashed lines are switched by firmware and off at boot. "probe:" names the part to measure each rail on. The LTE module runs from VBAT, not the 5 V boost.](guides/figs/coordinator/rails.svg)

![half:Bench order. Each stage is soldered, then powered at the supply setting on the right, then signed off. Raise a current limit only after the stage has passed at the lower one.](guides/figs/coordinator/powerup.svg)

### Tools and consumables

- [ ] Temperature-controlled iron: fine conical tip (0.4–0.8 mm) and a 2–3 mm chisel or hoof tip
- [ ] Hot-air station, 8–10 mm nozzle. It is needed for one job: the ESP32's centre ground pad. A bottom preheater helps but is optional.
- [ ] Flux (no-clean gel or pen), 0.5–0.8 mm solder, wick, IPA and a brush, Kapton tape or foil
- [ ] Multimeter with a beeping continuity mode and a mA range
- [ ] **Current-limited bench supply**, 0–6 V, at least 2.5 A (the LTE bursts reach about 2 A)
- [ ] An inline USB-C power meter, and a USB-C cable that carries data
- [ ] A 3.3 V USB-UART adapter (for H14, only if native USB won't enumerate)
- [ ] For §6: an activated SIM with data (check which size the 7Semi Pico's holder takes) and a u.FL LTE antenna
- [ ] For §5: a leaf node, flashed and working, and the E220's SMA antenna
- [ ] For §7: two matched 18650 Li-ion cells, 4.2 V chemistry. **Not LiFePO4.**

Bench supply leads: + is usually red and − black, but go by the supply's printed marks.

### Iron and hot-air settings

These are starting points; station calibration varies. If a joint is slow to wet, go up
10–20 °C rather than dwelling.

| Job | Parts | Leaded (Sn63) | Lead-free | Tip / nozzle |
|---|---|---|---|---|
| Small SMD | 0603/0805 R and C, SOT-23 (Q1–Q11, U10), SOT-23-6 (D3) | 320–340 °C | 350–370 °C | fine conical |
| Medium SMD | SOT-223 (U5, U16), SMA diodes (D1, D2), 1812 PTC (F1), 220 µF cans (C1, C16) | 340–360 °C | 370–390 °C | 2 mm chisel |
| Fine pitch | USB-C U2 signal pads (about 0.5 mm, the finest on the board) | 320–340 °C | 350–370 °C | fine tip, lots of flux, drag, wick |
| Edge pads | ESP32 U13 edge pads (1.27 mm), TP4056 module U7 flat on its six pads | 330–350 °C | 360–380 °C | fine conical or small bevel |
| Through-hole | female strips, H14, U3/U9 terminals, U2 shell legs, U4 module pins | 340–360 °C | 370–390 °C | chisel |
| Big SMD | BT1 holder pads (5.3 × 7.35 mm) | 380–400 °C | 400–420 °C | largest chisel or hoof |
| **Hot air** | **U13 centre ground pad only** | 330–350 °C, low airflow | 360–380 °C, low airflow | 8–10 mm nozzle; bottom preheat 120–150 °C if you have it |

> **No hot air on:** BT1 (plastic body), C1/C16 (electrolytics), the female strips, the
> TP4056 or TPS61023 modules, or U2's plastic tongue.

Polarised and oriented parts, all checked against the silk before heat:
- D1 and D2: the band is the cathode.
- C1 and C16: the stripe or cut corner is −. C1's + is at the bottom.
- D3: pin-1 dot.
- SOT-23s fit only one way, but check that no pin is lifted.

## 2. Bare board: before any solder

Do this on every board. A fab short found now costs nothing; found after the ESP32 is on, it
costs the module.

- [ ] Look: no scratches through the mask on the power tracks
- [ ] Look: the ESP32 antenna keepout (top edge, x 27–49 mm, cross-hatched in every board view) is bare, with no copper or silk

**Each rail to GND, meter on resistance.** A bare board reads open (OL) everywhere. A beep is
a fab short. GND is U3's − pad.

| ✓ | Rail | Probe at (pad) | Expect | Reading |
|---|---|---|---|---|
| [ ] | VIN_RAW | U3 + pad | OL | [[ ]] |
| [ ] | VBUS | D1 band-end pad | OL | [[ ]] |
| [ ] | SYS | D2 band-end pad | OL | [[ ]] |
| [ ] | VBAT | U9 + pad | OL | [[ ]] |
| [ ] | BAT_CELL_N | U9 − pad | OL | [[ ]] |
| [ ] | 5V | C8 pads (either is 5V or GND; one must be OL) | OL | [[ ]] |
| [ ] | 3V3P | U5 tab pad | OL | [[ ]] |
| [ ] | 3V3_ESP | U16 tab pad | OL | [[ ]] |
| [ ] | 5V_LORA | C1 + pad | OL | [[ ]] |
| [ ] | VBAT_LTE | H11 pin 6 (VBAT, bottom) | OL | [[ ]] |
| [ ] | LTE_IO | U10 output pad | OL | [[ ]] |

**Rail to rail.** On a bare board each pair below reads OL. The part named would join them
later.

- [ ] VBUS to SYS (D2) OL
- [ ] VBAT to SYS (Q1) OL
- [ ] VBAT to VBAT_LTE (Q7) OL
- [ ] 5V to 5V_LORA (Q2) OL
- [ ] 5V to 3V3P (U5) OL
- [ ] 5V to 3V3_ESP (U16) OL

**Battery holder pads (BT1, on the back).** Say it by end, not by left and right, because
left and right swap when you turn the board over:
- Both **+ pads** sit at the end **away from the USB-C**, the H14 end.
- Both **− pads** sit at the **USB-C end**.
- The back silk has a large + or − beside each pad (the view in §7).

- [ ] The two + pads beep to each other, and to U9 +
- [ ] The two − pads beep to each other, and to U9 −
- [ ] **The − pads do NOT beep to GND.** Board GND reaches the cells' negative only through U7's protection FETs, and U7 isn't fitted yet.
- [ ] VBAT to BAT_CELL_N: OL
- [ ] The holder, dry-fitted on its pegs: its moulded + marks sit at the + pads. Most holders put the spring at the − end, but trust the moulding.

**Footprints against the real modules.** These are the open items from the sheet. Lay each
module on its footprint and compare.

- [ ] **U4 TPS61023 module.** The library pinout VIN, GND, GND, 5V matches the module's own silk. If it doesn't, **stop**: don't solder it. Wire it with flying leads, or re-spin.
- [ ] **U8 DS3231.** The footprint row is SCL, SDA, VCC, GND from the bottom, the mirror of the sheet's §1. Find which way up the module must sit so its GND lands on the pad that beeps to GND. Orientation found: [[ ]]
- [ ] **EG800AK.** Its two holes line up with MH5/MH6 while its header sits in H11.
- [ ] **E220.** The 7-pin row and the antenna-end pins fit the variant you're fitting (T22D / T30D, circle one).

<!-- signoff: Bare-board check -->

## 3. Stage A: power section

Nothing that thinks goes on yet: just the parts that make the rails, and every small passive.
Every R and C goes on now. They're low and easy to reach, and the strap and gate pull-downs are
then in place before the ESP32 or any switch ever sees power.

![Stage A, top side. Hatched parts are fitted in this stage. Dotted outlines are U7 and BT1, which are on the back.](guides/figs/coordinator/board-stage-a.svg)

### Solder

- [ ] **U2 USB-C (16-pin), first**, while nothing blocks the iron. Flux, tack one corner pad, check alignment under a loupe, drag the signal row, then wick any bridges. Solder the four shell legs from the back.
- [ ] U2 inspected under a loupe: no bridges on the signal row
- [ ] All 0603/0805 resistors except R23 and R24, which wait for §6:
  - 100 k: R3–R7, R10, R11, R19–R22, R25
  - 10 k: R12, R13, R26–R31
  - 5.1 k: R1, R2 (USB-C CC pull-downs; without them a USB-C charger supplies no VBUS)
- [ ] All 0603/0805 capacitors:
  - 10 µF: C2, C4, C7, C20
  - 22 µF: C8, C12, C17, C21
  - 100 nF: C3, C5, C6, C10, C22
  - 1 µF: C18, C19, C23
- [ ] F1 (1812 PTC)
- [ ] D1 (SMAJ5.0A), band per silk
- [ ] D2 (SS34), band per silk
- [ ] Q1 (AO3401A)
- [ ] U5 and U16 (AMS1117-3.3, SOT-223), tabs soldered with the chisel tip
- [ ] **U4 TPS61023 boost module**, only if its pinout passed in §2. It mounts on its own four pins. Keep x 43–55 mm clear on top for its body.
- [ ] U3 (KF301 5.0 mm, "5V IN") and U9 (KF128 3.81 mm, "EXT 1S CELL") terminals

![half:Stage A, back side: U7, the TP4056 module, flat on six pads with its own USB-C on the bottom edge.](guides/figs/coordinator/board-stage-a-back.svg)

**U7 TP4056 module, on the back.** Once it's soldered flat it's hard to remove, and a module
turned round bypasses the protection. So:

- [ ] Charge current decided. Most HW-373 modules ship with a 1.2 k PROG resistor (1 A); a 2 k gives about 580 mA, gentler in a closed box. Read the module's marking ("122" = 1.2 k). Fitted: [[k | 1.2 or 2]]
- [ ] Dry-fit: U7's B− beeps to U9 −, and its B+/OUT+ beeps to U9 +
- [ ] Soldered: carrier pads tinned, module placed with its USB-C on the bottom edge, each edge hole heated until solder flows through to the pad below

### Gate A, part 1: 5 V input, no cells

> Supply **5.00 V, 100 mA limit**, into U3 "5V IN": + to +, − to −. **Never above 5.5 V.**
> D1 starts clamping from about 6.4 V, and that trips F1. Set the voltage, then the limit,
> then connect. If the current jumps to the limit, switch off and look for the short.

| ✓ | Check | Probe at | Expect | Reading |
|---|---|---|---|---|
| [ ] | Supply current | the supply | tens of mA at most | [[mA]] |
| [ ] | VBUS | D1 band | 4.90–5.00 V | [[V]] |
| [ ] | SYS | D2 band | VBUS − 0.3 to 0.45 V | [[V]] |
| [ ] | VBAT (no cell fitted) | U9 + | wanders up to about 4.2 V; U7's LEDs may flicker | [[V]] |
| [ ] | 5V | U4's 5V pin | 4.90–5.10 V | [[V]] |
| [ ] | 3V3P | U5 tab | 3.23–3.37 V | [[V]] |
| [ ] | 3V3_ESP | U16 tab | 3.23–3.37 V | [[V]] |
| [ ] | VBUS_SENSE | R5/R6 junction (GPIO5 divider) | about half of VBUS | [[V]] |
| [ ] | VBAT_SENSE | R3/R4 junction (GPIO4 divider) | about half of VBAT | [[V]] |
| [ ] | 5V_LORA, VBAT_LTE | C1 +, H11 pin 6 | 0 V (switches not fitted) | [[V]] |
| [ ] | Warmth after 30 s | U4, U5, U16, U7 | barely warm | [[ ]] |

The R3–R7 row holds two dividers. Which junction is which is a guess from the sheet's order;
confirm it on the schematic, or just find the pair that reads half of VBUS.

- [ ] Same test from **U2 USB-C**, with a USB-C charger, C-to-C cable and the inline meter: VBUS comes up. If it doesn't, R1/R2 are missing or bridged.

> **Never feed U2, U3 and U7's own USB-C at the same time** from different supplies.

### Gate A, part 2: the bench supply in place of the cells

> 5 V input off. Supply **3.70 V, 100 mA limit**, into U9 "EXT 1S CELL". U9 is in parallel
> with BT1, behind the same protection. **Nothing on the cell side stops a reversed cell (as
> drawn)**: check + and − twice.

| ✓ | Check | Probe at | Expect | Reading |
|---|---|---|---|---|
| [ ] | Supply current | the supply | a little more than Gate A1 (the boost works harder) | [[mA]] |
| [ ] | VBAT | U9 + | 3.70 V | [[V]] |
| [ ] | SYS | D2 band | just under VBAT (Q1 on) | [[V]] |
| [ ] | 5V | U4's 5V pin | 4.90–5.10 V | [[V]] |
| [ ] | 3V3P / 3V3_ESP | U5 tab / U16 tab | 3.23–3.37 V | [[V]] |

Sweep the supply down slowly:

- [ ] At 3.4 V everything holds. This is where the LTE module will later drop out.
- [ ] At 3.0 V everything still holds
- [ ] The DW01A cut-off, where the supply current falls to almost nothing: [[V | 2.3–2.5 V]]
- [ ] Back up: it releases at [[V | about 3.0 V]]. If VBAT stays at 0 V, apply 5 V to U3 once to release the protection.

Don't test the 5 V hand-over with the bench supply on U9. With 5 V present, U7 tries to charge
the supply, and most supplies can't sink current. That test is in §7, with real cells.

<!-- signoff: Stage A -->

## 4. Stage B: ESP32-S3

![Stage B. Pin 1 is top-left, just below the antenna end. The antenna sits over the cross-hatched keepout. The centre ground pad needs hot air, so fit U13 before the battery holder closes off the back.](guides/figs/coordinator/board-stage-b.svg)

### Solder

- [ ] The strap and gate passives from Stage A are all there: R20 (GPIO45: sets **3.3 V flash**, which the N8R2 needs), R22 (GPIO46), R25 (GPIO36), R30 + C23 (EN), R31 (GPIO0), and the GPIO7 pull-down
- [ ] R30, C22 and C23 (just left of the module) covered with Kapton or foil
- [ ] Centre ground pad on the board tinned **thinly and flat**. A dome lifts the module and starves the edge pads.
- [ ] Flux on, module placed with its antenna on the top edge over the keepout, edge pads lined up
- [ ] Hot air from the top in slow circles (and preheat from below if you can) until the module settles and self-aligns. Time taken: [[s | measure]]
- [ ] Cooled, then all 40 edge pads soldered with the iron and flux
- [ ] All 40 edge pads inspected under a loupe
- [ ] D3 (USBLC6-2SC6), pin-1 dot per silk
- [ ] SW1 RESET, SW2 BOOT
- [ ] H14 (1 × 3 male, UART0)

No hot air? The sheet notes that pins 1 and 40 also ground the module, so it runs on its
edge pads alone. But the centre pad is the intended ground and heat path.

![The strap pins and the two ways in. GPIO45 and GPIO46 must read 0 at reset; the 100 k pull-downs hold them there, and they also keep the LTE and Core1262 switches off.](guides/figs/coordinator/straps.svg)

### Gate B: power and strap levels

> Supply **5.00 V, 150 mA limit**, into U3, or USB-C from the Mac through the inline meter.

| ✓ | Check | Probe at | Expect | Reading |
|---|---|---|---|---|
| [ ] | Current, first second | the supply / meter | a short rise as it boots | [[mA]] |
| [ ] | Current, settled (blank flash: ROM bootloader) | | steady | [[mA]] |
| [ ] | EN | C23 | 3.2–3.4 V | [[V]] |
| [ ] | EN while RESET held | C23 | 0 V | [[V]] |
| [ ] | GPIO0 | R31 | 3.2–3.4 V | [[V]] |
| [ ] | GPIO45 | R20 | below 0.3 V | [[V]] |
| [ ] | GPIO46 | R22 | below 0.3 V | [[V]] |

### First flash

The bare WROOM's native USB (USB-Serial/JTAG on GPIO19/20, through D3) enumerates as
`/dev/cu.usbmodem*`, as the DevKitC's native port did. It's a hardware peripheral, so it
appears even with empty flash. esptool resets into the bootloader over it, with no BOOT/RESET
dance.

The image is the firmware README's: MicroPython v1.28.0, the standard `ESP32_GENERIC_S3`
build. The N8R2 has quad PSRAM, so not the SPIRAM_OCT build.

- [ ] `ls /dev/cu.usbmodem*` shows a port: [[ ]]

```bash
pip install esptool mpremote
```

```bash
cd firmware/coordinator && curl -O https://micropython.org/resources/firmware/ESP32_GENERIC_S3-20260406-v1.28.0.bin
```

```bash
esptool.py --chip esp32s3 --port /dev/cu.usbmodem* erase_flash
```

```bash
cd firmware/coordinator && esptool.py --chip esp32s3 --port /dev/cu.usbmodem* write_flash -z 0 ESP32_GENERIC_S3-20260406-v1.28.0.bin
```

- [ ] esptool reports `ESP32-S3`, 8 MB of flash and 2 MB of embedded PSRAM
- [ ] Erase done, write done, hash verified

### Serial hello

```bash
mpremote connect /dev/cu.usbmodem* exec "import machine, esp32, gc; print('hello from', machine.unique_id().hex(), 'temp', esp32.mcu_temperature(), 'C, free', gc.mem_free())"
```

- [ ] Prints a hello. Unique id: [[ ]]
- [ ] Free memory: [[bytes | about 1.9 MB (the PSRAM)]]
- [ ] Chip temperature: [[°C | room + a few]]

**If the port doesn't appear:**
1. Hold BOOT (SW2), tap RESET (SW1), release BOOT. This forces download mode.
2. Still nothing: use **H14** with a 3.3 V USB-UART adapter. Adapter RX goes to H14 TX,
   adapter TX to H14 RX, and GND to GND. Adapter wire colours vary, so go by its printed
   labels. H14 has no auto-reset, so do the BOOT/RESET sequence by hand before each esptool
   command. The adapter appears as `/dev/cu.usbserial-*`; that is not the leaf's UPDI dongle,
   so check which device you're pointing at.
3. Then §10.

Don't install the app yet. §5 and §6 run on bare MicroPython, so nothing else is fighting for
the pins.

<!-- signoff: Stage B -->

## 5. Stage C: E220 radio

![Stage C. The E220 plugs into a 1 × 7 strip with its body running left; the SMA antenna hangs off the left edge. Pin 1 (M0) is at the bottom of the row.](guides/figs/coordinator/board-stage-c.svg)

### Solder

- [ ] Q2 (AO3401A) and Q3 (2N7002): the E220 power switch
- [ ] C1 220 µF, **+ at the bottom** (check the silk)
- [ ] The 1 × 7 female strip in U18's row. Solder one pin, plug the module in to check the strip is square, then do the rest.
- [ ] Female strips for the antenna-end pins of your variant: T22D / T30D (circle one)

> **Screw the SMA antenna onto the E220 before it ever transmits.**

### Gate C: the switch, then config mode

> Supply **5.00 V into U3, 500 mA limit** (1.2 A for a T30D). Paste into the REPL (Ctrl-E,
> paste, Ctrl-D):

```python
from machine import Pin, UART
import time
m0 = Pin(8, Pin.OUT, value=1); m1 = Pin(9, Pin.OUT, value=1)   # PROGRAM mode, driven BEFORE power (lokki rule)
aux = Pin(10, Pin.IN)
lora_pwr = Pin(7, Pin.OUT, value=0)                            # LORA_PWR: high = on
u = UART(1, baudrate=9600, tx=17, rx=18, timeout=300)          # GPIO17 -> E220 RXD, GPIO18 <- E220 TXD
```

Module **unplugged**:

| ✓ | Check | Probe at | Expect | Reading |
|---|---|---|---|---|
| [ ] | `lora_pwr.value(1)` | C1 + | 4.90–5.10 V | [[V]] |
| [ ] | `lora_pwr.value(0)` | C1 + | 0 V (may decay slowly) | [[V]] |
| [ ] | RESET held | C1 + | 0 V | [[V]] |

Module **plugged in**, power off, then `lora_pwr.value(1)`:

- [ ] `time.sleep_ms(200); print(aux.value())` prints `1`. A 0 means no power or a bad joint (§10).
- [ ] Supply current rises by: [[mA | about 17 (datasheet RX, at 5 V)]]
- [ ] Register read in config mode, a reply starting `0xC1` (or `0xC2`) plus 8 bytes:

```python
u.read(); u.write(bytes([0xC1, 0x00, 0x08])); time.sleep_ms(300); print(u.read())
```

Reply: [[ ]]

- [ ] The reply came with TX/RX as drawn. If it only works with `tx` and `rx` swapped (BRINGUP.md trap 3), note it for rev1: [[ ]]
- [ ] `m0.value(0); m1.value(0)` puts it back in NORMAL mode

### Link test against a leaf

Follow the ladder in [../../firmware/BRINGUP.md](../../firmware/BRINGUP.md), steps 4 and 5,
with one change. The diag scripts don't know about GPIO7, so **power the radio before the
script runs**: prepend these two lines to the copy you put on the board.

```python
from machine import Pin
Pin(8, Pin.OUT, value=0); Pin(9, Pin.OUT, value=0); Pin(7, Pin.OUT, value=1)   # M0/M1 low, then power
```

The diag scripts flash a WS2812 on GPIO48. There isn't one here, so read the console instead.

- [ ] **Step 4, coordinator TX → leaf RX.** Leaf on `make DIAG_LORARX=1`, coordinator on `diag/coord_tx.py`. The leaf's long flash means it received.
- [ ] **Step 5, leaf TX → coordinator RX.** Leaf on `make DIAG_LORATXC=1`, coordinator on `diag/coord_rx.py`. Frames print with an RSSI.
- [ ] RSSI at 1–2 m: [[dBm | measure]]
- [ ] Current during the coordinator's TX in step 4: [[mA | +110 at 5 V (T22D); +620 (T30D)]]
- [ ] The 5V rail sags by at most: [[V | measure]]

A T30D at full power is the case the boost module's rating has to cover (sheet §2).

<!-- signoff: Stage C -->

## 6. Stage D: LTE

![Stage D. The EG800AK plugs into H11 and bolts down on two 8.5 mm M2 standoffs. H11 pin 1 (RST, not connected) is at the top, and pin 6 (VBAT) at the bottom.](guides/figs/coordinator/board-stage-d.svg)

### Solder

- [ ] Q7 (AO3401A, LTE supply switch) and Q8 (2N7002)
- [ ] C16 220 µF, + per silk
- [ ] U10 (XC6206P182MR, 1.8 V)
- [ ] Q9 (2N7002, PWRKEY driver)
- [ ] Q10, Q11 (BSS138 level shifters)
- [ ] **R23 and R24 left off.** §6 measures the module's logic level first. Keep a 0603 0 Ω on hand: R24 isn't in the BOM.
- [ ] H11, the 1 × 6 female strip (8.5 mm, through-hole)
- [ ] 8.5 mm nylon M2 standoffs in MH5 and MH6

> **Fit the u.FL antenna before the module is ever powered.** LTE transmitting into an open
> connector can damage the module. u.FL connectors survive only a few dozen matings, so press
> straight and leave it on.

> **The LTE module runs from VBAT, not the 5 V input.** On USB alone, VBAT is only U7's
> current-limited output (1 A at most), and the module bursts to about 2 A. Every LTE test
> runs on the bench supply at **U9, 3.70 V, 2.5 A limit**, or on cells. C16 covers the burst
> edges, which a bench supply responds to too slowly.

### Gate D, part 1: the supply switch (module not plugged in)

```python
from machine import Pin
lte_pwr = Pin(46, Pin.OUT, value=0)   # LTE_PWR, high = on
```

| ✓ | Check | Probe at | Expect | Reading |
|---|---|---|---|---|
| [ ] | `LTE_PWR` low | H11 pin 6 (or C16 +) | 0 V | [[V]] |
| [ ] | `lte_pwr.value(1)` | H11 pin 6 | = VBAT; no change in supply current | [[V]] |
| [ ] | `lte_pwr.value(0)` | H11 pin 6 | back to 0 V (may decay slowly) | [[V]] |
| [ ] | RESET held | H11 pin 6 | 0 V | [[V]] |
| [ ] | During an esptool flash | H11 pin 6 | 0 V | [[V]] |

### Gate D, part 2: logic level, then the link

Plug the module in, `lte_pwr.value(1)`, and power it on with `lte_on()` (next block). Measure
its **TX pin, H11 pin 4, at idle**:

- [ ] Module TX idle: [[V | 1.8 or 3.3]]
- [ ] About 1.8 V → fit **R23** (LTE_IO from U10). About 3.3 V → fit **R24** (LTE_IO = 3V3P). **Never both.** Fitted: R23 / R24 (circle one)
- [ ] Back-feed check. With the module plugged in and `LTE_PWR` off, H11 pin 6 reads [[V | near 0]]. LTE_IO may stay up while the module is off; if this reads hundreds of mV, the shifters' 10 k pull-ups are powering the module through its IO pins. Note it for rev1.

### Power-on and AT checks

Paste (Ctrl-E, paste, Ctrl-D):

```python
from machine import Pin, UART
import time
lte_pwr = Pin(46, Pin.OUT, value=0)   # LTE_PWR: high = module supply on
key = Pin(36, Pin.OUT, value=0)       # LTE_KEY: high pulls PWRKEY low via Q9
lte = UART(2, baudrate=115200, tx=15, rx=35, timeout=100)   # GPIO15 -> module RX, GPIO35 <- module TX

def rd(ms=1000):
    t = time.ticks_ms(); out = b""
    while time.ticks_diff(time.ticks_ms(), t) < ms:
        c = lte.read()
        if c: out += c
        time.sleep_ms(20)
    if out: print(out.decode("utf-8", "replace"))

def at(cmd, ms=1000):
    lte.read()
    lte.write(cmd + "\r\n")
    rd(ms)

def lte_on(pulse_ms=800):
    lte_pwr.value(1); time.sleep_ms(100)
    key.value(1); time.sleep_ms(pulse_ms); key.value(0)
    rd(8000)                          # Quectel modules usually print RDY when booted

def lte_off():
    at("AT+QPOWD", 3000)              # orderly power-down, then cut the supply
    lte_pwr.value(0)
```

Check these in the EG800AK hardware design guide and AT manual first:

- [ ] PWRKEY pulse length. 800 ms is a guess in the usual Quectel range. Used: [[ms | per datasheet]]
- [ ] Default baud. 115200 is the usual Quectel default. Used: [[baud]]
- [ ] Does the 7Semi Pico power itself on when VIN appears? Watch its LED and the supply current after `lte_pwr.value(1)`, before any key pulse. yes / no
- [ ] Current while the module boots: [[mA | measure]]

Work down the ladder. Go to the next rung only when this one answers.

| ✓ | Rung | Command | Good answer | Reply |
|---|---|---|---|---|
| [ ] | UART alive | `at("AT")` | `OK` | [[ ]] |
| [ ] | Identity | `at("ATI")` | Quectel, EG800AK, revision | [[ ]] |
| [ ] | SIM | `at("AT+CPIN?")` | `+CPIN: READY` | [[ ]] |
| [ ] | SIM id | `at("AT+QCCID")` | the ICCID printed on the card | [[ ]] |
| [ ] | Signal | `at("AT+CSQ")` | `+CSQ: n,99`, n from about 10 to 31 (99 = none) | [[ ]] |
| [ ] | Registered | `at("AT+CEREG?")` | `0,1` home or `0,5` roaming (`0,2` = still searching) | [[ ]] |
| [ ] | Operator and band | `at("AT+COPS?")`, `at("AT+QNWINFO")` | operator name, B3/B5/B8/B40 etc. | [[ ]] |

The first attach can take a minute: ask `AT+CEREG?` a few times rather than once.

### Data test to the cloud

APN by operator: Jio `jionet`, Airtel `airtelgprs.com`, Vi `www`. These are the usual
consumer APNs; check yours with the operator.

```python
at('AT+QICSGP=1,1,"jionet","","",0')               # context 1, IPv4, APN, no auth
at("AT+QIACT=1", 15000)                            # activate; can take seconds
at("AT+QIACT?")                                    # +QIACT: 1,1,1,"<your IP>"
at('AT+QIDNSGIP=1,"live.forsyth.starstucklab.com"', 8000)
at('AT+QIOPEN=1,0,"TCP","live.forsyth.starstucklab.com",1883,0,1', 15000)   # the MQTT port
```

- [ ] `AT+QIACT?` gives an IP: [[ ]]
- [ ] DNS gives [[ | 165.232.191.72]]
- [ ] `+QIOPEN: 0,0`: the broker port is reachable over LTE. Then `at("AT+QICLOSE=0")`. A non-zero code is Quectel's error number; look it up in the TCP/IP AT manual.

To see the droplet answer HTTP, use port 80. Caddy answers plain HTTP with a redirect to
HTTPS, so any status line proves the round trip:

```python
at('AT+QIOPEN=1,0,"TCP","live.forsyth.starstucklab.com",80,0,1', 15000)
at("AT+QISEND=0", 500)                             # wait for the > prompt
lte.write(b"GET /api/v1/health HTTP/1.1\r\nHost: live.forsyth.starstucklab.com\r\nConnection: close\r\n\r\n\x1a")
rd(8000)                                           # SEND OK, then +QIURC: "recv",... with HTTP/1.1 308
at("AT+QICLOSE=0")
```

- [ ] An HTTP status line came back: [[ | HTTP/1.1 308]]

The droplet has no AAAA record yet, so stay on IPv4.

**Current during attach.** On the bench supply at U9, watch through `AT+QIACT` and the first
`QIOPEN`.

- [ ] Peak current: [[A | up to about 2]]
- [ ] Average current: [[mA | measure]]
- [ ] No reset and no VBAT drop-out. If there is one, the prime suspect is U7's DW01A + 8205A over-current trip, which sits somewhere around a few amps (§10).
- [ ] `lte_off()`: current falls back to the pre-LTE figure

<!-- signoff: Stage D -->

## 7. Stages E and F: the other modules, the holder, the cells

![half:Stage E. The W5500 on two 1 × 6 strips with its RJ45 over the right edge; the DS3231 on its 4-pin row only; the OLED, spare and Qwiic headers along y 63.](guides/figs/coordinator/board-stage-e.svg)

### Stage E: solder

- [ ] U6 W5500: two 1 × 6 female strips, rows 20.32 mm apart, RJ45 end to the right edge
- [ ] W5500 pin 1 (GND, at the RJ45 end of its row) beeps to GND before the module goes in
- [ ] U8 DS3231: a 4-pin female strip, in the orientation found in §2
- [ ] **The DS3231's coin-cell charging resistor removed, or an LIR2032 fitted.** The stock circuit cooks a CR2032.
- [ ] H9 (OLED, 1 × 4 SMD female) and H10 (spare GPIO, SMD female)
- [ ] U1 Qwiic (SM04B-SRSS-TB)
- [ ] U12 Core1262 and its switch (Q5, Q6) left off for now. R20 already holds `SX_PWR` low.

![half:The back, as you see it with the board turned over left to right. Both + pads are at the end away from the USB-C; both − pads are at the USB-C end. The large + and − are on the silk.](guides/figs/coordinator/board-stage-f-back.svg)

### Stage F: the battery holder (back), last

- [ ] The §2 beep checks repeated
- [ ] One pad tinned; holder tacked with its pegs in the locating holes; moulded + at the + pads
- [ ] All four pads soldered with the big tip at the "Big SMD" setting. They sit on 0.8 mm tracks with no pour under the holder, so they wet faster than a pour pad would. Still, let each one flow fully under the tab.
- [ ] Re-beep: + tabs to U9 +, − tabs to U9 −, − tabs **not** to GND
- [ ] Flux cleaned off with IPA; the whole board inspected under a loupe

### The cells

- [ ] Cell 1: [[V]] · Cell 2: [[V]] · difference [[V | 0.05 or less]]. They go straight into parallel, so a big difference means a big current from one into the other.
- [ ] 5 V off; both cells in, **+ at the + pads**. VBAT at U9 +: [[V]]
- [ ] SYS, 5V, 3V3P and 3V3_ESP as in Gate A part 2
- [ ] 5 V applied at U3 (bench supply 5.00 V, **1.5 A limit**). U7's charge LED lights.
- [ ] Charge current, the rise in 5 V input current: [[mA | about 1000 (1.2 k) or 580 (2 k)]]
- [ ] **Hand-over.** With the ESP32 running (an idle REPL is enough), remove the 5 V. The board does not reset: `mpremote` stays connected, or the uptime keeps counting once the app is in.
- [ ] 5 V restored: still no reset
- [ ] Dip on the 5V rail at hand-over (scope, if you have one): [[V | measure]]
- [ ] After 10 minutes of charging, U7 is warm but not too hot to touch. Too hot means fit the 2 k PROG resistor.

<!-- signoff: Stages E and F -->

## 8. Full system against live.forsyth.starstucklab.com

### Firmware on

From the firmware README's install section:

```bash
cd firmware/coordinator && ./provision.sh --port /dev/cu.usbmodemXXX --ssid "<ssid>" --pass '<pass>'
```

```bash
cd firmware/coordinator && ./install.sh --port /dev/cu.usbmodemXXX
```

- [ ] `provision.sh` done. It rotates the `coordinator-01` broker password on the droplet over SSH and registers the bench station. Copy the SSID from a WiFi scan: iOS hotspots use a typographic apostrophe.
- [ ] `install.sh` done

**Stopgap for §0 item 1, until the firmware drives `LORA_PWR`.** Put these lines at the end of
the device's `boot.py`. It runs before `main.py`, so the E220 probe finds a powered radio, with
M0/M1 low before power goes on. `install.sh` overwrites `boot.py`, so re-add them after every
install until the real fix lands.

```python
from machine import Pin
Pin(8, Pin.OUT, value=0); Pin(9, Pin.OUT, value=0); Pin(7, Pin.OUT, value=1)
```

- [ ] Stopgap added to the device's `boot.py`

LTE as the uplink isn't part of this test; the firmware can't do it yet (§0 item 2). Allow about
20 s after a reset before `/api/status` answers. A ping answers sooner, but that
only proves WiFi.

### The checks

- [ ] **Bench mode** (no E220, or no stopgap). `/api/status` says `mode: bench`:

```bash
curl -s http://forsyth.local/api/status
```

- [ ] The `bench` station is fresh on the cloud. Latest `ts`: [[ | within 60 s of now]]

```bash
curl -s https://live.forsyth.starstucklab.com/api/v1/stations/bench/latest
```

- [ ] **Normal mode.** E220 in, stopgap in, reset. The log at `http://forsyth.local/` shows `e220: configured`, and `/api/status` says `mode: normal`.
- [ ] **A real leaf.** `leaf-01` on its normal build. The coordinator log shows `rx leaf-01 STATUS …`, and `/api/status` shows `frames: {'leaf-01': 1}`.
- [ ] Fresh `leaf-01` reading on the cloud, and `leaf-01` not `stale` in health:

```bash
curl -s https://live.forsyth.starstucklab.com/api/v1/stations/leaf-01/latest
```

```bash
curl -s https://live.forsyth.starstucklab.com/api/v1/health
```

- [ ] **Mains failure.** Cells in, leaf reporting. Pull the 5 V for at least two report intervals: [[min]]. Uptime keeps counting with no reboot, and readings keep arriving on live.forsyth.
- [ ] 5 V restored: charge LED on, no reboot
- [ ] **Network failure.** WiFi access point off: the page shows spooling and readings buffer to `spool.jsonl`. Back on: the spool drains and the gap fills in on the dashboard.
- [ ] **Ethernet** (if the W5500 is fitted). `mpremote exec "import network; print(hasattr(network, 'PHY_W5500'))"` prints: True / False. If True: `NETWORK["mode"] = "eth+wifi"` in the device's `config.py`, reset, and repeat the bench and network-failure checks with the cable in and out.
- [ ] **DS3231** (if fitted). The boot log says `clock: DS3231 present at 0x68`. With WiFi off at boot, the clock is still right.


<!-- signoff: Full system -->

## 9. Power budget and the gates

The coordinator never sleeps, so the budget that matters is **how long the cells carry it
through a power cut**. The sheet's estimate is about 0.4 A average from the cells (WiFi or
Ethernet up, radio in RX): roughly 12–16 h on two 3000 mAh 18650s.

> **Method.** No cells in BT1, no 5 V. Bench supply **3.70 V into U9**. The supply's current is
> then exactly what the cells would supply. Let each configuration settle for a minute, then
> read the average.

| ✓ | Configuration | Expect (from the cells, at 3.7 V) | Reading |
|---|---|---|---|
| [ ] | ESP32 in REPL, WiFi off, all gates off | *first board: record it* | [[mA]] |
| [ ] | + WiFi associated, app running (bench mode) | a large share of 0.4 A | [[mA]] |
| [ ] | + E220 powered, RX | + about 25 (17 mA at 5 V, through the boost) | [[mA]] |
| [ ] | + W5500 linked (`eth+wifi`) | + 130–180 at 3.3 V, through U5 and the boost | [[mA]] |
| [ ] | + LTE registered, idle | *first board: record it* | [[mA]] |
| [ ] | + LTE during attach / TCP open | peaks up to about 2 A | [[A]] |
| [ ] | Deployed configuration, total | 0.4 A (sheet estimate) | [[mA]] |

**Each switch must be off when it says off.**

| ✓ | Switch | GPIO | Off: check | Reading |
|---|---|---|---|---|
| [ ] | E220 (Q2/Q3) | 7 `LORA_PWR` | C1 + = 0 V; current drops by the E220's share | [[V]] |
| [ ] | LTE (Q7/Q8) | 46 `LTE_PWR` | H11 pin 6 ≈ 0 V, with the module plugged in; current back to the pre-LTE figure | [[V]] |
| [ ] | Core1262 (Q5/Q6) | 45 `SX_PWR` | only if Q5 is fitted: Q5 drain = 0 V | [[V]] |
| [ ] | All three, RESET held | — | all three rails at 0 V | [[V]] |

- [ ] **Backup time** = 6.0 Ah ÷ the deployed total in A = [[h | 12 or more]]

If it comes out well short of 12 h, the usual suspects are the W5500 and WiFi both being up
(`eth+wifi` keeps WiFi warm), and LTE left registered.

<!-- signoff: Power budget -->

## 10. Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| Supply hits its current limit on connection | short on a rail; AMS1117 or a diode reversed; bridge on U2 | the §2 table again, unpowered; at a 100 mA limit, feel which part warms |
| USB-C charger gives no VBUS; a USB-A-to-C cable works | R1/R2 missing, open or bridged | 5.1 k from each CC pad to GND |
| VBUS fine, SYS 0 V on 5 V input | D2 reversed or open; F1 open | diode test across D2; U3 + against D1's band (across F1) |
| 5V ≈ SYS instead of 5.0 V, or 0 V | U4 not running: pinout (§2), open joint, module rating | U4's VIN and 5V pins against its silk |
| Works on 5 V, dead on cells | Q1 not turning on; DW01A latched | VBAT vs SYS with VBUS at 0; apply 5 V once |
| VBAT 0 V with the supply on U9 | U7's B− pad open; protection latched; polarity reversed | beep U9 − to U7 B−; apply 5 V once |
| No `/dev/cu.usbmodem*` | 3V3_ESP missing; EN held low (C23/R30); D3 or U2 signal pads bridged or open; charge-only cable | Gate B levels; BOOT + RESET; H14 (§4) |
| Flash errors, or a boot loop with flash errors | GPIO45 high selects 1.8 V flash | R20 fitted? GPIO45 at 0 V? |
| Resets when WiFi starts | 3V3_ESP dipping: C21/C22, U16, the boost at its limit, supply limit too low | raise the limit to 500 mA; scope 3V3_ESP |
| `e220: AUX stuck low at boot` | radio unpowered (`LORA_PWR` not driven: §0 item 1); bad VCC joint; C1 reversed | C1 + voltage; AUX after GPIO7 high |
| `e220: config echo mismatch`, or `None` replies | TX/RX the other way round; M0/M1 not in PROGRAM; weak supply | §5 register read both ways; BRINGUP.md traps |
| Bytes arrive garbled | channel, air rate or crypt mismatch with the leaf | `config.LORA` against the leaf's build (BRINGUP.md "production radio config") |
| Coordinator TX reaches the leaf; leaf TX never arrives | the leaf's TX supply, not RF | BRINGUP.md ladder: step 4 passes, step 5 fails |
| LTE: no reply to `AT` | not powered on (pulse length, or still booting); R23/R24 wrong or missing; wrong baud | module LED; H11 pin 4 idle level; try 9600 and 115200 |
| LTE: `+CPIN: NOT INSERTED` or an error | SIM not seated, wrong size, or PIN-locked | reseat; `AT+CPIN?` after a power cycle |
| LTE: `+CEREG: 0,2` for minutes | antenna off or loose; no coverage on its bands; SIM not provisioned | u.FL seated; `AT+CSQ`; the same SIM in a phone at the same spot |
| LTE resets or drops during attach | VBAT below about 3.4 V under the burst; supply limit too low; DW01A over-current trip on cells | scope H11 pin 6 during `QIACT`; retest at U9 with a 2.5 A limit |
| `QIOPEN` fails with a DNS error | wrong APN; PDP context not active | `AT+QIACT?` shows an IP; `AT+QIDNSGIP` |
| W5500 never links | build lacks `PHY_W5500`; RST (GPIO16) floating low; module the wrong way round | `hasattr(network, 'PHY_W5500')`; RST level; RJ45 to the right edge |
| No DS3231 | 4-pin row the wrong way round (§2); no 3V3P at the module | `i2c.scan()` on SDA 1 / SCL 2: 0x68, and 0x57 for its EEPROM |
| OLED dark | many 0.96" OLEDs swap VCC and GND; `OLED["enabled"]` is False | the module's pin order against H9's silk (GND, VCC, SCL, SDA) |
| Charge LED never shows charged | cells unmatched or failing; PROG too high for the copper | cell voltages after an hour; feel U7 |

## 11. Results to write back

Once the first board passes, copy these into the reference sheet, so the next board has real
expected values in place of "first board: record it".

| ✓ | What | Value |
|---|---|---|
| [ ] | TPS61023 module pinout as built | [[ ]] |
| [ ] | DS3231 orientation | [[ ]] |
| [ ] | EG800AK UART level, and the link fitted | [[ ]] |
| [ ] | PWRKEY pulse, and whether the module self-powers | [[ ]] |
| [ ] | Idle currents: Gate A1, A2, B | [[ ]] |
| [ ] | E220 RX and TX currents, 5V sag | [[ ]] |
| [ ] | LTE attach peak and average | [[ ]] |
| [ ] | Deployed total and backup hours | [[ ]] |
| [ ] | Anything that only worked differently from the drawing | [[ ]] |

<!-- signoff: Write-back -->
