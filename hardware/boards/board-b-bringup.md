# Board B rev0: solder, bring-up and test

The bench procedure for the trimmed Board B rev0 (58 x 70 mm), from opening the JLCPCB bag to I2C edges on a scope over the full cable. The design sheet, [board-b-environment.md](board-b-environment.md), stays the source of truth for nets and parts. This guide is built for paper: print it, tick each box as you go, write measured values into the boxes, and sign off each stage.

**How to read it.** A square box means do it and tick it. A wide box is for a value you measure, with its unit after it and the expected value in brackets. A dashed `verify` tag means check this against a datasheet or the part before trusting it. Nothing in this guide relies on colour, so it reads the same printed in black and white.

**Status.** Written 2026-11-22, before the boards (JLC order W2026111811337290, 5 boards) and the hand parts arrived. None of it has been tried on this board yet. The source is `hardware/boards/board-b-bringup.md`; rebuild the PDF with `python3 hardware/boards/guides/build.py board-b-bringup`.

| Who fits it | Parts |
|---|---|
| JLC (Economic PCBA, top side) | U1 SHT40 (0x44), U2 TE MS5607-02BA03 (0x76), R1 (SDA) and R2 (SCL) 10 k pull-ups to VBAT, C1-C3 100 nF, C8 10 uF |
| You, by hand | J1 XH-8 right-angle through-hole (Sunrom 5397), J2 PH-5 SMD vertical (Sunrom 6335), J3 2x5 1.27 mm female socket on the **back** (Sunrom 8171) |
| Nobody (DNP) | J4 PicoBlade (PMS5003 only), J5 fallback pads, R7, R8 |

**Fit J3 only for a PMS7003.** With a PMS5003, leave J3 off: its 4.3 mm body would sit under the PMS5003 and hold it off the foam (design sheet §3, decision 8). The PMS on hand is a PMS7003, so this guide fits J3.

## 0. Before you start

![fig:power-flow](The whole bring-up on one page. Each box is a stage in this guide; tick it when its stage is signed off. A failed check means stop, fix it with the Troubleshooting table, and repeat that box before going on.)

### 0.1 Firmware state

Since 2026-11-22, `firmware/leaf/src/sensors.c` has drivers for both soldered sensors. **Neither has run on a real part yet.**

- **SHT40.** `sht_read()` tries the SHT4x first (`0xFD`, RH = -6 + 125·S/65535) at 0x44 and 0x45, then the SHT3x and SHTC3. Once an address answers as an SHT4x it never gets the SHT3x command `0x24 0x00`: to an SHT4x, 0x24 switches the heater on for 1 s.
- **MS5607.** Reset, PROM with AN520 CRC-4, D1 and D2 at OSR 4096, then MS5607 first- and second-order compensation. Pressure goes out in the READING's `pressure_pa`. It is probed before any Bosch chip-ID read, which goes to 0x76 only when no MS5607 answers there.
- **AS3935.** The driver at 0x03 works, but `AS3935_TUNING_CAP` stays at the placeholder 0 until the tune in §5.5.
- **PMS7003 and the 5V_AQI gate** already work in production firmware.
- **No I2C scan.** The leaf has no console (the UART goes to the radio). Stage 5 uses a MicroPython bench host instead; the script is in the appendix and gives a second opinion on the leaf drivers.

Check off:

- [ ] `git log firmware/leaf/src/sensors.c` shows the SHT4x and MS5607 drivers committed. Commit: [[ | short hash]]
- [ ] `make check` in `firmware/leaf` passes (runs the maths against TE's worked example on the host).
- [ ] Board A is flashed with that build.

> **Note:** on Board A, readings with no temperature, RH or pressure and `FLP_F_I2C_FAULT` set mean the drivers or the harness. Check the drivers against the bench script before blaming the board. All steps up to the end of Stage 4 need no new firmware.

### 0.2 On the bench

- [ ] Board B rev0 boards from JLC, plus Sunrom 5397 (J1), 6335 (J2) and 8171 (J3)
- [ ] PMS7003 and the DFRobot SEN0290 lightning module
- [ ] Spectra 8-core shielded cable, the GX16-8 set, XH-8, XH-5, XH-4, PH-5 and PH-4 housings, XH and PH crimps, Dupont F-F jumpers
- [ ] SN-01B crimper, wire strippers, flush cutters, heat-shrink (2, 3 and 10 mm)
- [ ] Iron with a fine chisel tip, no-clean flux, solder, wick, loupe, two strips to rest the board on
- [ ] Multimeter with a µA range; bench supply with two channels (3.3 V and 5 V) and current limits
- [ ] USB-serial dongle (switch on 3V3), a 3.3 V MicroPython board, a scope
- [ ] Board A, flashed (see 0.1), with its cell

[[sign]]

## 1. Incoming inspection

Do this on every board you plan to build, before any soldering. You have five boards: put any that fail aside with a note on the bag.

![fig:board-front](The front as it arrives, drawn from the gerbers JLC was sent. Hatched pads are yours to solder. A dashed frame is a JLC-fitted part; a dotted frame stays empty. Black dots mark pin 1. The dotted strips down both long edges are the 2.5 mm rail keep-outs, bare on both sides: rest the board on these.)

### 1.1 Look (loupe)

- [ ] **U1 SHT40**, on the slotted tongue at the top edge: pin 1 at the top left, as in Figure 2. In JLC's placement preview (2026-11-18) both U1's and U2's pin 1 were top left. Check the mark against Sensirion's package drawing **[verify]**.
- [ ] **U2 MS5607**, at (45, 55.5) mm beside the J5 pads: pin 1 at the top left, by the silkscreen "1" next to J5's VBAT pad **[verify against TE's package drawing]**.
- [ ] The tongue isn't cracked, and both 1.2 mm slots are clear.
- [ ] U2's metal cap is clean, with no flux or paste near its port. The board was ordered with Board Cleaning unticked, so some no-clean residue elsewhere is normal: leave it.
- [ ] No solder balls or bridges at U1's DFN pads, U2's 8 pads, or the 0805s.
- [ ] J3's 10 pads (back), J2's 5 pads and 2 tabs (front) and J1's 8 holes are bright and flat.

### 1.2 Meter at J1's holes

J1 isn't fitted yet, so probe its plated holes. From the front, with the bottom edge towards you, pin 1 (VBAT) is the **right-hand** hole, under the "VBAT" silk. The silk reads `PTX PRX 5V IRQ SCL SDA GND VBAT` from left to right. Pin n here is GX16-8 pin n later. The sensors' protection diodes can pull a reading a little low with the leads one way round: if 10 k reads as 9 k, swap the leads before suspecting anything.

| Done | Between | Reading | Fault if |
|---|---|---|---|
| [ ] | VBAT (1) and GND (2), both ways round | [[k | climbs past 1 k]] | steady and low: a short at a cap, U1, U2, J2 or J5 |
| [ ] | 5V_AQI (6) and GND (2) | [[ | open (OL)]] | any reading |
| [ ] | 5V_AQI (6) and VBAT (1) | [[ | open (OL)]] | any reading |
| [ ] | SDA (3) and VBAT (1) | [[k | 10 k (R1)]] | open: R1 missing; 0: a bridge |
| [ ] | SCL (4) and VBAT (1) | [[k | 10 k (R2)]] | as above |
| [ ] | SDA (3) and SCL (4) | [[k | about 20 k]] | low: SDA and SCL bridged |
| [ ] | SDA, SCL and IRQ (5), each to GND | [[ | no short]] | a short at U1, U2 or J2 |
| [ ] | PMS_RX (7) and PMS_TX (8), each to everything else | [[ | open]] | any reading |

Continuity, pad to pad. Use Figure 4 for J3's pad numbers.

| Done | From J1 pin | To |
|---|---|---|
| [ ] | 1 VBAT | J2 pad 1 (the end with the silk triangle), J5 "VBAT" pad, one end of C1, C2, C3, C8, R1, R2 |
| [ ] | 2 GND | J2's two tab pads; J3 pads 3 and 4 |
| [ ] | 3 SDA | J2 pad 4; J5 "SDA" pad |
| [ ] | 4 SCL | J2 pad 3; J5 "SCL" pad |
| [ ] | 5 IRQ | J2 pad 5 |
| [ ] | 6 5V_AQI | J3 pads 1 and 2 |
| [ ] | 7 PMS_RX | J3 pad 8 |
| [ ] | 8 PMS_TX | J3 pad 10 |
| [ ] | R7 pad / R8 pad | J3 pad 6 (PMS_RESET) / J3 pad 9 (PMS_SET) |
| [ ] | J3 pads 5 and 7 | nothing |

[[sign]]

## 2. Hand soldering

Solder **J3 first** (back, the finest pitch, needs the board flat), **then J2** (front SMD), **then J1 last** (through-hole and the tallest, so it would rock the board if fitted earlier).

![fig:board-back](The back, turned over left to right with the bottom edge still towards you. J3 is near the lower left; its pad 1 is at the bottom of the right-hand column. From this side J1's pin 1 (VBAT) is at the LEFT end.)

### 2.1 Set-up

- [ ] **Flux:** no-clean. Don't wash the board afterwards. Washing can damage the MS5607 (it's why Board Cleaning was unticked), and Sensirion warns against solvents on the SHT4x. If you must clean near J1 to J3, brush on a little IPA well away from the tongue and U2, and let it dry fully.
- [ ] **Iron:** about 330 to 350 °C for leaded solder, 360 to 380 °C for lead-free. Keep each joint to a few seconds so the plastics don't soften.
- [ ] **Support:** rest the board on two strips under the dotted rail keep-outs (Figures 2 and 3). Never lay it face-down on U1's tongue or U2's cap.

### 2.2 J3: 2x5 1.27 mm socket, on the back

![fig:j3-map](J3's pads as you see them from the back. Each pad is labelled with its net, the PMS7003 pin that lands on it, and where it goes on the board.)

![fig:pms-side](How the PMS7003 sits once J3 is fitted: board, socket, foam and sensor. The cable tie runs through TIE1 and TIE2 and around the sensor.)

1. [ ] **Dry-fit:** push the socket onto the PMS7003's header and lay the sensor on the back, label face to the board, vents to the bottom edge, inside the silk outline. The socket lands on J3's pads. Then measure the foam gap: [[mm | a few mm; the socket is 4.3 mm tall]]
2. [ ] Pull the socket off the sensor. Never solder with the sensor attached: its body covers the socket's legs, and flux fumes don't belong in its optics.
3. [ ] **Orientation doesn't matter electrically.** A 2x5 female socket is the same turned 180°, so every contact lands on the pad under it. The net assignment is in the pads (Figure 4). Check that the socket body has no polarising feature that disagrees with the sensor's header **[verify on the part]**.
4. [ ] **Tails against pads:** the pads are 0.74 x 2.20 mm at 1.27 mm pitch, rows 3.6 mm apart, 5.8 mm over the outer ends. The 8171's 1.95 mm tails should sit inside them. It's the version without side pins, because the board has no peg holes.
5. [ ] Tin **one corner pad** lightly. Place the socket, reflow that pad, and check every tail is centred.
6. [ ] Tack the opposite corner. Press the socket flat while you reflow both tacks; a tilted socket eats the foam gap.
7. [ ] Flux and solder the remaining tails. The gap between pads is about 0.5 mm: check each pair for bridges, and wick a bridge off rather than adding solder.
8. [ ] **Through the socket:** push a single 1.27 mm pin, or a thin stiff wire, into each contact. Contacts 1 and 2 reach J1.6, 3 and 4 reach GND, 8 reaches J1.7, 10 reaches J1.8, 6 reaches R7 and 9 reaches R8.
9. [ ] Each contact against its neighbours: no shorts.

### 2.3 J2: PH-5 SMD vertical, front, top left

1. [ ] The 6335 is a generic part: check its legs and tabs against J2's pads before heating anything **[verify on the part]**. The legs leave the body on one side and the tabs on the other, so it fits one way only: **five legs on the five pads, tabs on the two big pads**. Pad 1 (VBAT) is at the right end, by the silk triangle; the silk reads `IRQ SDA SCL GND VBAT` from left to right.
2. [ ] Tack one tab. Check all five legs sit on their pads and the body is flat.
3. [ ] Solder the five legs.
4. [ ] **Solder both tabs generously.** They take the force of every plug and unplug.
5. [ ] Continuity from J2 pads 1, 2, 3, 4, 5 to J1 pins 1, 2, **4, 3**, 5: VBAT, GND, SCL, SDA, IRQ. J2 has SCL before SDA; J1 has SDA before SCL.

### 2.4 J1: XH-8 right-angle, through-hole

1. [ ] Fit it from the **front**. The housing lies flat with its **mouth pointing down, out of the bottom edge** (silk "XH-8 TO BOARD A"). Pin 1 is at the right, under "VBAT".
2. [ ] Solder **one end pin** from the back. Check the housing is flat and square to the edge; reheat to adjust if needed.
3. [ ] Solder the other seven pins.
4. [ ] Trim the leads to about 1 mm.

### 2.5 After soldering

- [ ] Repeat the §1.2 short checks at J1's pins. Every row should read as before.
- [ ] **Don't plug in the PMS7003 yet.**

[[sign]]

## 3. Cables

All three cables use the **Spectra 8003-8GY-7**: 8-core shielded, 7/0.18 tinned, so about 0.18 mm² (24 AWG) per core, 6.0 mm OD. The ENV run is the full cable. The box pigtail uses single cores from the off-cut, and the lightning lead five cores of it.

### 3.1 Test crimp with the SN-01B

![fig:crimp](What a good crimp looks like under the loupe, and the two ways it most often goes wrong.)

The SN-01B is rated 20 to 28 AWG (0.08 to 0.5 mm²), so 0.18 mm² is in range. The listing names no connector families; a buyer review says it's fine on XH 2.5, and its sibling SN-01BM lists PH and XH. **Do one XH and one PH test crimp on scrap core before any housing.**

| Done | Step | XH | PH |
|---|---|---|---|
| [ ] | Strip length that fills the barrel and reaches the insulation wings | [[mm | about 2 mm]] | [[mm | about 2 mm]] |
| [ ] | Die slot that closes both pairs of wings | [[ | record]] | [[ | record]] |
| [ ] | Close the ratchet fully: it releases only at the end of the stroke | [ ] | [ ] |
| [ ] | Loupe: wings rolled into the strands, short brush, insulation gripped (Figure 6) | [ ] | [ ] |
| [ ] | PH only: the core's insulation fits under PH's small insulation wings **[verify]** | | [ ] |
| [ ] | Pull test: hold the contact in pliers and pull the wire hard; nothing moves | [ ] | [ ] |
| [ ] | Into a housing with the lance towards the window until it clicks; tug back, it stays | [ ] | [ ] |

If a contact goes into the wrong cavity, lift its lance through the window with a needle and draw it out. Don't force it.

### 3.2 ENV cable: XH-8 at Board B, GX16-8 plug at the box

![fig:env-cable](The ENV cable. Pin n at the XH-8 is cup n at the GX16-8. The braid (dashed) is connected at the box end only. Write each core's colour in its box as you crimp, so the record reads e.g. "red (VBAT)".)

- [ ] Measure the route: J1, out of the screen base, along the crossarm, down the mast's west slot, into the ENV port. Length: [[m | about 2 m incl. drip loops]]
- [ ] **Pairing.** Design sheet §5 pairs SDA with GND, SCL with VBAT, PMS_RX with PMS_TX, and 5V_AQI with IRQ. Are the cores twisted in pairs? [[ | yes / no]] If not, the pairing does nothing; just record the colours.

**Box end (GX16-8 plug):**

1. [ ] **Slide the plug's rear parts and 10 mm heat-shrink onto the cable first.** Forgetting this means unsoldering eight cups.
2. [ ] Strip the jacket. Comb the braid back, twist it into a lead and sleeve it.
3. [ ] Tin the cups and the cores. Put 2 mm heat-shrink on each core, solder it, and shrink the sleeve over the cup.
4. [ ] **Braid into cup 2 with the GND core.** All eight pins are in use, so cup 2 is the only GND at this end. Design sheet §5 grounds the shield at the box end only.
5. [ ] Cup numbers are moulded into the insert: GX cup n = J1 pin n.

**Board B end (XH-8 housing):**

1. [ ] Cut the braid back flush with the jacket and cover it with 10 mm heat-shrink, so no strand can reach J1. **The braid connects to nothing at this end.**
2. [ ] Crimp eight XH contacts.
3. [ ] **Find pin 1 on the housing:** plug the empty housing into J1 and mark the cavity over pin 1 (VBAT, the right-hand end) with a pen. Then insert the contacts in pin order from there.

**Test the finished cable before it goes near a board:**

- [ ] GX cup n to XH cavity n: continuity for all eight.
- [ ] Every pin against every other pin: open.
- [ ] Braid to XH pin 2: continuity, through cup 2. Braid to every other XH pin: open.

### 3.3 Box pigtail: GX16-8 socket to Board A J4 and J5

![fig:pigtail](The pigtail inside the box. Cups 1 to 5 go to the XH-5 for Board A J4. Cups 6, 2, 7, 8 go to the XH-4 for J5. Cup 2 feeds both, so it carries two wires.)

| Done | GX socket cup | Net | Goes to | Board A pin |
|---|---|---|---|---|
| [ ] | 1 | VBAT | XH-5 cavity 1 | J4.1 |
| [ ] | 2 | GND | XH-5 cavity 2 | J4.2 |
| [ ] | 3 | SDA | XH-5 cavity 3 | J4.3 |
| [ ] | 4 | SCL | XH-5 cavity 4 | J4.4 |
| [ ] | 5 | AS3935_IRQ | XH-5 cavity 5 | J4.5 |
| [ ] | 6 | 5V_AQI | XH-4 cavity 1 | J5.1 |
| [ ] | 2 (second wire) | GND | XH-4 cavity 2 | J5.2 |
| [ ] | 7 | PMS_RX | XH-4 cavity 3 | J5.3 (UART_TX) |
| [ ] | 8 | PMS_TX | XH-4 cavity 4 | J5.4 (UART_RX) |

- [ ] Cut the wires to the box layout. Length: [[mm | to fit the box]]
- [ ] **Cup 2:** tin its two wires together and solder them as one.
- [ ] Mark pin 1 on each housing as in §3.2, using Board A's J4 and J5.
- [ ] Every XH contact against every other: open, except XH-5.2 and XH-4.2 (both GND), which show continuity.

### 3.4 Lightning lead: PH-5 at J2, Gravity PH-4 plus IRQ at the module

![fig:lightning](The lightning lead. PH-5 cavities 1 to 4 go to the module's Gravity plug as + − C D; cavity 5 is the IRQ wire, ending in a Dupont female on the module's IRQ pin.)

- [ ] Choose how to build it. Either reuse the SEN0290's own Gravity lead (keep its PH-4, crimp a PH-5 on the other end, add an IRQ wire), or build it from 5 off-cut cores with a new PH-4. Measure the Gravity lead you have: [[mm | must reach J2 to the screen cap]]
- [ ] Off-cut only: the sheets give its braid no job. Trim it back at both ends under heat-shrink, or strip the jacket off this short run.
- [ ] **Confirm the Gravity pin order on the module's silk** (design sheet Open items). Plug an empty PH-4 into the module and mark which cavity meets `+`, `−`, `C`, `D`.
- [ ] Crimp and insert: PH-5 cavity 1 VBAT to `+`, 2 GND to `−`, 3 SCL to `C`, 4 SDA to `D`.
- [ ] **IRQ Dupont:** cut a female-female jumper in half and keep the end with its housing. Solder its wire to the IRQ core; cover the joint with 2 mm heat-shrink, and 3 mm over that.
- [ ] Test: PH-5 cavity to module-end cavity for all five rows, and every pin against every other: open.

[[sign]]

## 4. Power-up

Four steps, each adding one thing. Stop at the first surprise.

### 4.1 Board B alone, on a bench supply

No PMS, no AS3935 module, nothing on SDA or SCL.

1. [ ] Set the supply to **3.30 V, 10 mA limit**. Feed J1 pin 1 (VBAT) and pin 2 (GND) through the ENV cable's XH-8, or with two Dupont females on J1's pins.
2. [ ] Switch on. Supply's meter: [[A | 0.000 A; mA = fault, back to §1.2]]
3. [ ] **Idle current**, with the meter on µA in series with VBAT: [[µA | single digits at most]] The MS5607's standby is 0.14 µA max, and the SHT4x idles below a µA per Sensirion **[verify]**. Don't measure with an **unpowered** I2C host on the bus: R1 and R2 then feed its protection diodes, about 0.33 mA per line, and it looks like a fault.
4. [ ] Across C1 (U1): [[V | 3.30 V]] Across C2 (U2): [[V | 3.30 V]] At J2 pad 1: [[V | 3.30 V]]
5. [ ] 5V_AQI at J1.6 (nothing feeds it yet): [[V | 0 V]]

### 4.2 Add the AS3935 module

1. [ ] Plug the lightning lead into J2 and the module. Raise the limit to 20 mA.
2. [ ] Idle current with the module: [[µA | about 60 to 80 µA for the AS3935 (Board A sheet)]] Note whether the SEN0290 has a power LED or regulator that adds to it **[verify on the module]**.

### 4.3 PMS7003 on its own 5 V rail

1. [ ] Plug the PMS7003 into J3, label face to the board, vents to the bottom edge (Figure 5). Put in the foam tape; leave the cable tie off for now.
2. [ ] VBAT stays at 3.3 V. Feed **5.0 V into J1 pin 6** (5V_AQI) from the second channel at a **200 mA limit**, with the grounds joined.
3. [ ] The fan starts. 5 V current: [[mA | up to 100 mA (Board A sheet)]]
4. [ ] **Frames without firmware:** connect only the USB-serial dongle's **RX** to J1 pin 8 (PMS_TX) and its GND to pin 2. Keep its switch on 3V3, and leave its power pins unconnected. Then run the command below. Frames seen: [[ | 42 4d 00 1c repeating]]
5. [ ] If frames arrive, J3's mapping, pad 10 and both 5 V pads are proven at once. Switch the 5 V off, then VBAT.

```
python3 -c "import serial; s=serial.Serial('/dev/tty.usbserial-XXXX', 9600, timeout=3); print(s.read(64).hex())"
```

The command needs pyserial. The PMS7003 sends frames at 9600 8N1 with 3.3 V logic as soon as it's powered, without being asked.

### 4.4 On Board A, through the full cable

> **Stop:** power Board A from its cell, or from a supply at about 3.3 V with at least a 1 A limit. A dongle's 3V3 pin or a tight current limit folds under the E220's TX surge, and the leaf reset-loops (a repeating 2-blink). That is the leaf's recurring failure. Take only UPDI and GND from the dongle. Keep the cell above 2.9 V (`BATT_LOW_MV`), or the firmware skips PMS runs.

1. [ ] With Board A off, plug in: XH-8 into Board B J1, GX plug into the box socket, the pigtail's XH-5 into J4 and its XH-4 into J5.
2. [ ] With Board A still off, measure each line to VBAT at Board A's J4. This is every pull-up on the line in parallel: R1 or R2, plus any on the SEN0290 or Board A. SDA: [[k | 10 k or less]] SCL: [[k | 10 k or less]] Stage 5.7 needs these.
3. [ ] Power up. VBAT at Board B J2 pad 1: [[V | within a few mV of Board A's VBAT]]
4. [ ] **5V_AQI gate,** at J1 pin 6. Between PMS runs: [[V | 0 V (EN_AQI low, TPS61023 off)]] During a run, at J3: [[V | 4.9 V or more (4.95 V at Board A, about 40 mV lost in 2 m)]]
5. [ ] Board A's sleep current with Board B attached: [[µA | about 65 to 85 µA (Board A target)]]
6. [ ] The AS3935 module was plugged in **before** boot. `as3935_init()` runs only at boot; after two failures the IRQ pin is disabled until reboot. A 5 s button hold forces a reset and re-detect.
7. [ ] The first READING carries temperature, RH and `pressure_pa`, and `FLP_F_I2C_FAULT` is clear. If not, see the note in §0.1.

[[sign]]

## 5. Sensor tests

### 5.1 Bench host

Any 3.3 V board running MicroPython will do (an ESP32 dev board is the coordinator's lineage). Board B's own 10 k pull-ups are enough, so leave the host's pull-ups off.

| Done | Host | Board B J1 |
|---|---|---|
| [ ] | 3V3 (or keep the bench supply on VBAT and only join the grounds) | pin 1 VBAT |
| [ ] | GND | pin 2 |
| [ ] | SDA pin | pin 3 |
| [ ] | SCL pin | pin 4 |
| [ ] | a free input (optional) | pin 5 IRQ |

- [ ] `mpremote cp board_b_bench.py :`, then `mpremote repl` and `import board_b_bench as b`. The script is in the appendix. On import it asserts its own MS5607 maths against TE's worked example.

### 5.2 I2C scan

- [ ] `b.scan()` prints: [[ | 0x44, 0x76, and 0x03 with the module on J2]]
- [ ] The SEN0290's address switch matches 0x03 (firmware `AS3935_I2C_ADDR`) **[verify on the module]**.

> **Note:** MicroPython's `I2C.scan()` covers only 0x08 to 0x77, so it never shows the AS3935. The SEN0290's addresses (0x01 to 0x03) sit in I2C's reserved range, so the script probes them directly. If you see 0x77 instead of 0x76, U2's CSB pads 4 and 5 aren't reaching VBAT. Every address answering means SDA is stuck low; a hang means SCL is stuck low.

### 5.3 SHT40

`b.sht40()` returns °C and %RH. The CRC is Sensirion's CRC-8 (poly 0x31, init 0xFF), and RH = -6 + 125·S/65535, clamped to 0..100.

- [ ] Temperature next to a reference thermometer, both settled for some minutes. Reference: [[°C]] SHT40: [[°C | within the two instruments' accuracy; SHT40 ±0.2 °C typ]]
- [ ] RH next to a reference hygrometer, if you have one. Reference: [[%RH]] SHT40: [[%RH | SHT40 ±1.8 %RH typ]] A large offset after soldering usually means contamination or heat; Sensirion's handling notes describe a reconditioning bake **[verify the numbers before trying it]**.
- [ ] **Heat check** (design sheet §9.2): read the SHT40, run the PMS7003 for 30 s, read again. Rise: [[°C | small; any rise is the PMS heating the tongue]]
- [ ] The leaf's reading on Board A agrees with the bench host's: [[°C | same within a few tenths]]

### 5.4 MS5607

`b.ms5607()` resets the part, reads the 8 PROM words, checks CRC-4 (TE AN520), converts D1 and D2 at OSR 4096, and compensates with the MS5607 constants, including second order.

- [ ] PROM CRC-4 passes.
- [ ] MS5607 temperature: [[°C | within a couple of °C of the SHT40]]
- [ ] Phone barometer in the same room: [[hPa]] MS5607: [[hPa | within ±2 hPa of the phone]]
- [ ] The leaf's `pressure_pa` on Board A agrees with the bench host's: [[hPa | same within a fraction of a hPa]]

> **Note:** compare against the phone, not a weather report. A phone shows **station** pressure; a forecast gives **sea-level** pressure, which at any real altitude is far higher. If pressure is wildly off, the code is using the MS5611's constants: the MS5607 uses OFF = C2·2¹⁷ + C4·dT/2⁶ and SENS = C1·2¹⁶ + C3·dT/2⁷. If CRC-4 fails, the PROM was read too soon after reset (it reloads for about 3 ms), the words came out of order, or the CRC nibble in word 7 wasn't masked. If D1 or D2 reads 0, the ADC was read before the conversion finished (up to 9.04 ms at OSR 4096).

The script's maths reproduces TE's worked example (C1 to C6 = 46372, 43981, 29059, 27842, 31553, 28165; D1 = 6465444, D2 = 8077636 give 20.00 °C and 1100.02 mbar). The AN520 CRC routine gives 0xB on AN520's test words; both were checked in CPython on 2026-11-22. The example never reaches the second-order branch (below 20 °C), so check that branch against the datasheet **[verify]**. Python's `//` floors where C truncates, a difference of at most 1 LSB on negative values.

### 5.5 AS3935: tune and disturbers

The antenna must resonate at 500 kHz ±3.5 %. `b.as3935_lco(cap)` puts the LC oscillator, divided by 128, on IRQ. Measure IRQ (J1 pin 5, or the module's IRQ pin) with a scope or a meter's Hz range. **Target 3906 Hz; 3769 to 4043 Hz is inside ±3.5 %.** Each cap step adds 8 pF. Do this with the module in its final place under the cap, since nearby metal shifts the antenna.

| cap | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hz | | | | | | | | | | | | | | | | |

- [ ] Best cap: [[ | 0 to 15, closest to 3906 Hz]] Written into `AS3935_TUNING_CAP` in `firmware/leaf/src/config.h`. [ ]
- [ ] `b.as3935_lco_off()` run.
- [ ] Register bits checked against the AS3935 datasheet **[verify: reg 0x03 bits 7:6 = LCO_FDIV, 0b11 = ÷128; reg 0x08 bit 7 = DISP_LCO]**.
- [ ] **On Board A:** a piezo-lighter click a few metres from the module gives an event (design sheet §9.4). Seen: [[ | lightning or disturber event]]
- [ ] Run the PMS7003 (set `aqi_every_n` to 1 by OTA TLV 0x02, or use a bench build with `AQI_EVERY_N_REPORTS 1`) and watch the disturber and noise counts in `ltg_stats`. Rise while the fan runs: [[ | record]] To see individual events, unmask disturbers by OTA TLV 0x03 for the test (INT 0x01 noise high, 0x04 disturber, 0x08 lightning).
- [ ] If the motor floods it, raise the noise floor, watchdog or spike rejection (TLV 0x03). Each step costs range; the real defence is distance between the module and the PMS.

### 5.6 PMS7003 on Board A

1. [ ] With `aqi_every_n` at 1, watch one cycle: 5V_AQI rises, the fan runs, 30 s warm-up (`PMS_WARMUP_S`), PM values appear in the next reading, the rail drops to 0 V.
2. [ ] **The radio still transmits afterwards.** The UART is shared between the E220 and the PMS.
3. [ ] Raw frames, optional: clip the dongle's RX (only RX and GND) onto J5 pin 4 / GX cup 8 during a run. Seen: [[ | 42 4d 00 1c]]
4. [ ] Set `aqi_every_n` back to 6.

### 5.7 I2C edges over the full cable

The firmware runs the bus at **100 kHz** (`twi.c`, MBAUD 20). For standard mode, I2C allows a **1000 ns** rise time, measured from 30 % to 70 % of VBAT. The rise time is about 0.85·R·C, so 10 k alone allows about **118 pF** of cable, pins and module. 2 m of cable may use most of that; the Spectra cable's capacitance per metre isn't on record **[verify]**.

- [ ] Scope SDA and SCL at Board A's J4, with the real cable and Board B fitted; trigger on a reading. SDA rise: [[ns | 1000 ns or less]] SCL rise: [[ns | 1000 ns or less]]
- [ ] The same at Board B's J1. SDA: [[ns | 1000 ns or less]] SCL: [[ns | 1000 ns or less]]
- [ ] The low level goes well under 0.3 x VBAT, and the high level reaches VBAT.
- [ ] If the edges are slow, swap R1 and R2 (0805) for lower values. 4.7 k doubles the allowance, and 2.2 k is within the 3 mA sink limit at 3.3 V (the minimum is about 1 k). Or lower the bus speed in `twi.c`. Fitted: [[k | 10 k as built]]

[[sign]]

## Troubleshooting

| Symptom | Likely cause | Check |
|---|---|---|
| Bench supply hits its limit at once | VBAT shorted to GND | §1.2; C8, C1-C3, J2 pads, U1's exposed pad |
| Idle current in the hundreds of µA with no module | unpowered host on SDA or SCL; a solder bridge | disconnect the host; repeat §1.2 |
| Scan finds nothing | SDA and SCL swapped in a cable; VBAT missing | 10 k from SDA and SCL to VBAT at J1; voltages at C1 and C2 |
| Every address answers | SDA held low | SDA to GND; U1's DFN; J2 |
| Scan hangs | SCL held low | SCL to GND; a crushed core |
| No 0x44 | U1 joint or rotation; cracked tongue | loupe on U1; continuity along the tongue traces |
| 0x44 on the bench host, but no T/RH in leaf readings | Board A on a build without the SHT4x driver; a driver fault | §0.1; compare with the bench script |
| 0x77, not 0x76 | U2's CSB (pads 4, 5) not at VBAT | reflow U2's pads 4 and 5 |
| MS5607 CRC-4 fails | read too soon after reset; word order; nibble not masked | §5.4 |
| Pressure off by a lot | MS5611 constants; no second order | §5.4 |
| Pressure far below the forecast | correct at altitude: station, not sea level | compare with a phone |
| AS3935 missing from the scan | MicroPython skips 0x00 to 0x07; address switch | probe 0x03 directly; the module's switch |
| AS3935 missing on Board A | module plugged in after boot; Gravity pins crossed | reboot (5 s hold); §3.4 against the module silk |
| No IRQ, sleep floor in mA | IRQ floating with no module | firmware disables it after two failed inits; plug in, reboot |
| LCO can't reach 3769 to 4043 Hz | metal near the antenna; damaged module | move it clear and re-tune; try in free air |
| Disturbers rise while the PMS runs | motor noise reaching the antenna | §5.5; more distance |
| PMS fan doesn't start | no 5V_AQI at J3 | J1.6, GX cup 6, XH-4 cavity 1, J5.1, J3 contacts 1 and 2; EN_AQI on Board A |
| Fan runs, no frames | RX and TX crossed; J3 contact 10 open | J1.8, GX 8, XH-4 cavity 4, J5.4; J3 contacts 8 and 10 |
| Frames garbled | wrong baud; E220 talking on the shared UART | 9600 8N1; radio parked during the PMS run |
| Leaf resets when the PMS or radio starts | supply folding: dongle 3V3, current limit, weak cell | cell or a 1 A+ supply (§4.4) |
| PMS never runs on Board A | cell under 2.9 V; `aqi_every_n` 0 | VBAT; the config |
| SHT40 warms when the PMS runs | PMS heat reaching the tongue | §5.3 heat check; slots open |
| Rise time over 1000 ns | too much capacitance for 10 k | §5.7 |
| Faults only at the box end | GND splice at GX cup 2; cold cup joint | cup 2 to XH-5.2 and XH-4.2 |
| Crimp pulls off | wrong die slot or strip length | §3.1 test crimp again |
| Contact backs out of its housing | lance flattened or not engaged | lift it out, re-bend the lance, re-seat it |

## Appendix: board_b_bench.py

MicroPython for the bench host in §5.1. Untested on hardware. The MS5607 maths and CRC-4 are checked as described in §5.4. Set `SCL` and `SDA` to your board's pins.

```python
# board_b_bench.py: Board B rev0 bench checks. MicroPython, any 3.3 V board.
from machine import I2C, Pin
import time

SCL, SDA = 9, 8                      # your board's pins
i2c = I2C(0, scl=Pin(SCL), sda=Pin(SDA), freq=100_000)
SHT, MS, AS = 0x44, 0x76, 0x03

def scan():
    found = i2c.scan()               # covers 0x08..0x77 only
    for a in (0x01, 0x02, 0x03):     # SEN0290 addresses sit below 0x08
        try:
            i2c.readfrom_mem(a, 0x00, 1)
            found.append(a)
        except OSError:
            pass
    print('found:', [hex(a) for a in sorted(found)])

# ---- SHT40 -----------------------------------------------------------------
def crc8(b):                         # Sensirion: poly 0x31, init 0xFF
    c = 0xFF
    for x in b:
        c ^= x
        for _ in range(8):
            c = ((c << 1) ^ 0x31) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c

def sht40():
    i2c.writeto(SHT, b'\xfd')        # measure T + RH, high precision
    time.sleep_ms(10)
    d = i2c.readfrom(SHT, 6)
    if crc8(d[0:2]) != d[2] or crc8(d[3:5]) != d[5]:
        raise ValueError('SHT40 CRC')
    t = -45 + 175 * ((d[0] << 8) | d[1]) / 65535
    rh = -6 + 125 * ((d[3] << 8) | d[4]) / 65535
    return t, min(max(rh, 0), 100)

# ---- MS5607 ----------------------------------------------------------------
def crc4(w):                         # TE AN520; w = the 8 PROM words
    w = list(w)
    w[7] &= 0xFF00                   # the CRC nibble itself is excluded
    r = 0
    for i in range(16):
        r ^= (w[i >> 1] & 0xFF) if i & 1 else (w[i >> 1] >> 8)
        for _ in range(8):
            r = ((r << 1) ^ 0x3000) & 0xFFFF if r & 0x8000 else (r << 1) & 0xFFFF
    return (r >> 12) & 0xF

def ms_prom():
    i2c.writeto(MS, b'\x1e')         # reset; PROM reloads
    time.sleep_ms(5)
    w = []
    for i in range(8):
        i2c.writeto(MS, bytes([0xA0 + 2 * i]))
        d = i2c.readfrom(MS, 2)
        w.append((d[0] << 8) | d[1])
    if crc4(w) != w[7] & 0xF:
        raise ValueError('MS5607 PROM CRC-4')
    return w

def ms_adc(cmd):
    i2c.writeto(MS, bytes([cmd]))    # 0x48 = D1, 0x58 = D2, both OSR 4096
    time.sleep_ms(10)                # 9.04 ms max at OSR 4096
    i2c.writeto(MS, b'\x00')         # ADC read
    d = i2c.readfrom(MS, 3)
    return (d[0] << 16) | (d[1] << 8) | d[2]

def ms_calc(C, D1, D2):              # MS5607 constants, NOT MS5611's
    dT = D2 - C[5] * 2**8
    T = 2000 + dT * C[6] // 2**23
    OFF = C[2] * 2**17 + C[4] * dT // 2**6
    SENS = C[1] * 2**16 + C[3] * dT // 2**7
    if T < 2000:                     # second order [verify vs datasheet]
        T2 = dT * dT // 2**31
        OFF2 = 61 * (T - 2000)**2 // 2**4
        SENS2 = 2 * (T - 2000)**2
        if T < -1500:
            OFF2 += 15 * (T + 1500)**2
            SENS2 += 8 * (T + 1500)**2
        T -= T2
        OFF -= OFF2
        SENS -= SENS2
    P = (D1 * SENS // 2**21 - OFF) // 2**15
    return T, P                      # 0.01 °C, 0.01 mbar

# TE's worked example: 20.00 °C, 1100.02 mbar
assert ms_calc([0, 46372, 43981, 29059, 27842, 31553, 28165],
               6465444, 8077636) == (2000, 110002)

def ms5607():
    C = ms_prom()
    T, P = ms_calc(C, ms_adc(0x48), ms_adc(0x58))
    return T / 100, P / 100          # °C, hPa

# ---- AS3935 (DFRobot SEN0290) ------------------------------------------------
def as3935_lco(cap):                 # LCO / 128 on IRQ: target 3906 Hz ±3.5 %
    i2c.writeto_mem(AS, 0x3C, b'\x96')                       # PRESET_DEFAULT
    time.sleep_ms(2)
    r3 = i2c.readfrom_mem(AS, 0x03, 1)[0]
    i2c.writeto_mem(AS, 0x03, bytes([(r3 & 0x3F) | 0xC0]))   # LCO_FDIV = /128
    i2c.writeto_mem(AS, 0x08, bytes([0x80 | (cap & 0x0F)]))  # DISP_LCO + TUN_CAP

def as3935_lco_off():
    r8 = i2c.readfrom_mem(AS, 0x08, 1)[0]
    i2c.writeto_mem(AS, 0x08, bytes([r8 & 0x0F]))
```
