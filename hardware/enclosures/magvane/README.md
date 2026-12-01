# Magnetic vane prototype (TMAG5273)

A stand-alone experiment: a wind vane that reads direction from a
TMAG5273 3D Hall sensor under a rod magnet lying across the axis, instead of the reed ring
and resistor ladder. It is **not part of the station kit**. The reed vanes in
[`../station`](../station/README.md) are what gets built; this is here to find
out whether a magnetic vane is worth a future revision.

**Status (2026-12-01): second design pass. The breakout is now modelled from
Evelta's photo, which has scale bars (see below). The shaft is now a bonded 5 mm rod
instead of the reed kit's M5 screw. Every part passes the build
checks and nothing collides, including the JST plug. Nothing has been printed or
bench-tested yet.**

![section](docs/magvane-section-yz.png)

*Section through the axis, gland on the right (+Y). The 4 × 10 mm rod magnet
(red) lies in a groove across a printed cap (orange) glued on the bottom of the
5 mm axle (dark grey). The axle's end stays 3 mm above the magnet. The TMAG5273 (black) is on the breakout (green) in the 2.5 mm
carrier (blue). The JST header (cream) and the mated plug (yellow) face the
gland.*

![carrier top](docs/magvane-carrier-top.png)

*Top view, cut just under the board. The chip sits at the far end of the board
from the JST, so the board is offset 7.6 mm toward the gland to put the chip on
the axis (red). Two pegs in the carrier come up through the board's holes on
either side of the chip. The orange circle is the magnet cap's sweep.*

Drawn by [`docs/tools/sections.py`](docs/tools/sections.py) and
`draw_sections.py`, headless.

![cutaway](docs/magvane-cutaway.png)

*Cutaway in FreeCAD, the +X half removed: rotor (teal) on the axle (dark
steel), the two 625s (silver) in the lid's tower, the magnet cap (orange)
with the rod magnet (red) over the chip on the breakout (green), and the
carrier (blue). The grub screw's hole is the horizontal bore in the hub.*

![overview](docs/magvane-iso.png)

To look round it yourself, run
[`docs/tools/show_in_freecad.py`](docs/tools/show_in_freecad.py) in FreeCAD's
Python console (the line to paste is at its top). It opens `out/magvane.FCStd`
with every part shown and colour-coded.

## Why it is worth testing

| | reed ladder (now) | TMAG5273 |
|---|---|---|
| standing current | 26–403 µA, ~223 µA average, all the time | 5 nA asleep; ~0.1–0.2 µA reading every 10 s |
| resolution | 16 sectors, 22.5° | continuous, 1/16° steps (accuracy set by the build) |
| wiring | analog line on the ADC (PA6) | the existing I2C bus (shares the sky pod's run) |
| per-unit tuning | lookup table from measured resistances | north offset and turn direction, set by `cal()` |

If it works, PA6 is free, and on the tinyAVR 2-series it should be a fully
asynchronous pin, which the anemometer needs to wake the leaf from
POWER_DOWN. Check the datasheet's asynchronous pin table first.

## What is shared with the station, and what is not

`build.py` imports `../station/lib.py`, `params.py` and `wind.py` and never
changes them. That gives this prototype the **same bearings, bearing tower
and vane rotor outline** as the reed kit, so the two vanes fly alike. The
rotor here adds a small pointer on its flange for the lid dial, and its radial
magnet pocket stays empty.

**What it does not share is the shaft (changed 2026-12-01).** The reed kit
clamps its bearings with an M5 screw, a printed spacer and a shim. How much play
that leaves depends on how hard the nut is turned and on the spacer's printed
length. Here the axle is a **plain 5 mm rod with both inner races bonded to it**
(Loctite 641), so nothing clamps the stack:

- **No spacer or shim.** Their printed lengths no longer matter.
- **No sideways slop.** A ground rod sits in the 5.000 mm bore with about 0.01 mm
  of gap. A screw shank is allowed to be as small as 4.82 mm.
- **No steel screw head above the magnet.** The axle's end stops 3 mm above it.
- **The rotor grips the top of the axle with an M3 grub screw** in a heat-set
  insert. Turn the vane to any angle before tightening it.

If the rod works out here, the same change suits the reed kit: nothing bigger
than 5 mm has to pass its PCB's 9.15 mm hole.

The prototype has its own parts:

- **Housing (`mv_body`):** vane only, no cup rotor. That removes the
  cup-screw head that would sit right under the sensor in a combined kit.
- **Foot:** two slotted tabs for M5 into T-nuts on the top of a horizontal
  2020, or for a bench.
- **PG7 gland:** on +Y, with the same locknut seat as the station housing.
- **Lid (`mv_lid`):** the station's bearing tower, plus a dial engraved on
  top: 16 ticks and a north arrow at −X.
- **Carriers (`mv_carrier_1p5`, `_2p5`, `_3p5`):** one per air gap. Each
  holds the breakout so its chip sits on the axis. A rib in the housing keys
  the carrier's rotation, and the gap value is engraved on top.
- **Magnet cap (`mv_mag_cap`):** epoxied onto the bottom of the axle. The
  rod magnet lies in a groove across its underside, its middle on the axis and
  its underside flush with the cap. A lip on top touches only the lower
  bearing's inner race. Pushing the cap up against it sets the magnet's height,
  and every air gap is worked out from that.
- **Rotor (`mv_vane_rotor`):** the reed kit's outline, with a 5 mm bore, an M3
  insert and grub screw on +Y, and the dial pointer.

## Why a rod, and why lying down

The sensor needs a field under the axis that lies flat and turns with the
vane. An ordinary disc, with N and S on its flat faces, gives a field that
points straight down and looks the same at every angle, so it can't be used.
The usual answer is a diametric disc (poles on the curved sides), but those
are hard to buy in India. A rod magnetised along its length, laid flat across
the axis, does the same job: under its middle the field runs flat from one
end to the other and turns with the vane.

Modelled at the real sizes, the 4 × 10 mm N52 rod is as forgiving as a 6 ×
2.5 mm diametric disc. With the chip 0.5 mm off the axis, the worst angle
error is under 0.5° at every gap. Its 10 mm length keeps the field even under
its middle.

Check each rod before fitting it: a compass carried along it should flip
between the two ends and stay quiet along the sides. If the poles are on the
sides instead, the rod has to stand upright, and this cap is the wrong one.

## The breakout (measured from the photo, 2026-12-01)

The 7Semi breakout (Evelta BO-10158) has no published drawing. Evelta's product
photo has the board on a 1 mm grid with 20 mm and 17 mm scale bars, which gives
about 30 px per mm. These numbers come from that photo, read to about 0.1 mm:

| | measured | in `mv_params.py` |
|---|---|---|
| board | 20.0 × 16.7 mm | `brk_l`, `brk_w` |
| chip centre from board centre | 7.6 mm away from the JST end, on the centre line | `brk_chip_dy = -7.6`, `brk_chip_dx = 0` |
| mounting holes | 2, about M2, 6.2 mm either side of the chip, on the chip's line | `brk_hole_dx`, `brk_hole_d` |
| connector | side-entry JST PH 4-pin (2.0 mm pitch), 12.4 wide, 7.9 deep | the header and the plug are modelled, so the clash check covers them |

What this changed in the model:

- **The cavity grew from 24 to 28 mm radius.** With the chip on the axis, the
  board reaches 17.6 mm toward the gland. At 24 mm the JST header's face was
  1.3 mm from the locknut, with no room for the plug.
- **Two pegs locate the board.** The holes sit either side of the chip, so
  pegs through them set the chip on the axis directly. The pocket only has to
  be roughly right. The pegs stand 0.8 mm proud of the board. Melt the tips
  over with a soldering iron, or use a dot of CA. Either is metal-free near
  the magnet.

Check with calipers when the board arrives, then rebuild:

- **The chip-to-hole spacing and `brk_chip_dy`.** The model says 0.5 mm off
  the axis costs under half a degree. `cal()` shows any big miss as a swing
  in |B| round the turn.
- **`brk_hole_d`.** The pegs are 0.3 mm under it.
- **`brk_plug_out`** (5 mm now). How far the mated plug and its wire bend
  reach past the board's edge. The build checks it against the locknut.

On the board, from the photo:

- **No LDO.** VIN goes straight to the chip, so feed it 3.3 V only. It also
  means there's no regulator quiescent current.
- **A PWR LED with a 1 k resistor ("01B").** It burns about 1 mA, so remove
  the LED or the resistor.
- **Two 2.2 k pull-ups ("222").** On the station bus they sit in parallel with
  Board B's 10 k, making about 1.8 k. That still sinks under 3 mA, so it is
  allowed, and it speeds up the edges on the long run. Scope it anyway (test
  plan step 6).
- **A 10 k ("01C") and one capacitor.** The 10 k is probably on INT.
- **The marking "52A1"** looks like the A1 variant (0x35). `info()` confirms it.
- **Tall parts near the chip:** only 0603-size passives within 7 mm. They are
  lower than the chip package, so the cap clears them. The JST header starts
  9.8 mm from the chip.

## Change something

1. Edit `mv_params.py` (millimetres; every value commented).
2. Run `./build.sh` (FreeCAD 1.x, about 20 s).
3. Read `out/report.md`. It lists the sensor stack, the carrier heights, and
   the estimated field at the chip for each gap.

To try a change without writing files:

    MV_CHECK=1 MV_SET="brk_w=25.4,brk_l=25.4" ./build.sh

## Hardware

Listed in `out/report.md`:

- 2 × 625ZZ bearings
- 5 mm rod, 34 mm long, as the axle. Order placed 2026-12-01 from Invento:
  - **SS202, hard chromed:** nearly non-magnetic, so it's the one for here.
  - **EN31:** use it if the SS rod measures loose.
  - Either way it should read 4.98–5.00 mm and a 625 should slide on without
    rocking.
  - Cut it square (a cut-off wheel for EN31) and deburr the ends.
- Loctite 641 (bearing retainer, medium strength) for the two inner races.
  Epoxy for the magnet cap.
- 1 × M3 × 10 grub screw, and one more M3 heat-set insert, for the rotor.
- 4 mm × 10 mm N52 rod magnet, poles on the ends (Magneticks "4 x 10mm",
  ₹399 for 30). N52 is usually rated to 80 °C, so keep the cap light-coloured.
- The breakout, or a bare TMAG5273**A1**QDBVR (Evelta, about ₹46). The A1
  variant sits at I2C address 0x35. The D1 variant is 0x44, which clashes with
  Board B's SHT4x.
- PG7 gland
- 3 × M3 heat-set inserts and screws for the lid
- 2 × M5 button heads and T-nuts

## Assembly

Press both bearings into the lid's tower as in the station guide. Then:

1. **Magnet into the cap.** Press the rod magnet into the groove until it sits
   flush with the cap's underside, centred end to end, and fix it with CA or
   epoxy. The groove's ends hold it if the glue lets go.
2. **Dry-fit the axle.** Slide it through both bearings. Each inner race
   should slide on with no rocking. If one rocks, try the other rod.
3. **Bond the axle.**
   - Clean the axle and both bores with isopropyl alcohol.
   - Set the axle so it sticks out **5.5 mm below the lid's underside**,
     about 10.5 mm above the tower top. That leaves the cap and the rotor a
     little slack.
   - Put one small drop of Loctite 641 where the axle enters each inner race,
     on the top face of the upper race and the bottom face of the lower one.
     It wicks into the fit. Use very little and wipe off the excess: 641 that
     creeps past a shield locks the bearing.
   - Leave it a full day with the lid level. Chrome and stainless cure slowly.
4. **Rotor on.** Fit an M3 insert in the hub's side hole. Slide the rotor
   down until its lip sits on the upper inner race, then snug the M3 × 10 grub
   screw.
5. **Cap on.** Epoxy the cap onto the axle's bottom end and push it up until
   its lip touches the lower inner race. Keep the epoxy off the bearing. The rim
   notch marks the groove's line: point it along the vane's spine, so the
   magnet lies along the vane and the north offset stays small. `cal()` takes
   out whatever is left.
6. **Gland and cable.** Fit the gland and its locknut before the carrier.
   Bring the 4-core cable in and plug it into the breakout.
7. **Breakout into the carrier.** Remove the PWR LED first. Seat the breakout
   over the two pegs, JST edge toward the gland. Melt the peg tips over with a
   soldering iron, or put a dot of CA on each. Keep both off the chip.
8. **Carrier into the housing.** Drop it in with its notch on the rib, then
   close the lid.

## Bench logger

[`bench/tmag_bench.py`](bench/tmag_bench.py) runs on any MicroPython board,
on its own, not on a leaf. Set the I2C pins at its top. It copies the
production duty cycle for every reading: wake from sleep, convert once, read,
sleep again.

- **`info()`:** checks the manufacturer ID and which range variant the chip is.
- **`read()` / `log(1)`:** angle (CORDIC and atan2 side by side), the X/Y/Z
  field in mT, |B| and temperature, as CSV.
- **`cal()`:** walks you through the 16 lid ticks. Prints the north offset,
  which way the sensor turns, the error at each tick, and how much |B| varies
  round the turn.
- **`sleep()`:** parks the chip asleep, so a meter in series with VCC reads
  the sleep current.

Three things in it are not confirmed from the datasheet text yet. The first
run checks the first one:

- **Result signedness:** X/Y/Z are read as signed 16-bit. The atan2 and
  CORDIC columns should agree.
- **Temperature constants** in `temp_c()`.
- **Conversion trigger:** the logger uses a short burst of continuous mode
  rather than the I2C trigger command, which was not found in the datasheet
  text.

## Test plan

Record each result in a table here as it comes in.

1. **Bring-up**
   - `info()` reads 0x5449 and VER 1.
   - Read the sleep current with `sleep()` and a µA meter. Expect a few nA,
     plus anything the breakout adds.
2. **Air gap** (each carrier: 1.5, 2.5, 3.5 mm)
   - Run `cal()` and note the worst and rms error and the |B| swing.
   - Compare |B| with the report's estimate (52 / 39 / 30 mT for the bare
     rod). The difference shows how much the axle's end bends the field.
   - Pick the gap with the lowest error that keeps |B| inside one range with
     margin.
3. **Centring**
   - Shim the cap 0.3 mm off-axis and repeat `cal()` once.
   - That shows how much the print's tolerance matters.
4. **Temperature**
   - `log(10)` over a day in the sun at a fixed vane angle.
   - The angle should not move as `temp` swings.
5. **Side by side**
   - Mount it on the same crossarm as a reed vane, at the same height and
     clear of each other.
   - Log both for a week and compare directions at matched times.
   - Expect agreement within the reed vane's 22.5° sectors, and a smoother
     trace from this one.
6. **On the station bus**
   - Only after the above. Plug it into a leaf's Qwiic run with the sky pod
     and scope SCL's rise time over the full cable length.
   - The bus is about 2–2.5 m on 10 k pull-ups, so slow the clock or stiffen
     the pull-ups if the rise time is over 1 µs.

## Open questions

- How much does the axle's end shift and shape the field? It sits 3 mm
  above the magnet and turns with it. That should cost a fixed offset, not a
  varying error, and less with SS202 than with EN31, but the bench decides.
- Does the bonded axle stay free of play outdoors? Rock the vane tip by hand
  before and after a month on the mast. If it holds, the reed kit gets the
  same axle.
- How much do rods vary from one to the next? Run `cal()` with two or three
  rods in the same cap and carrier: the spread in |B| shows it.
- If this goes into a revision, a small round PCB with the bare chip, two
  JST-SH connectors (bus in and out to the sky pod) and the anemometer reed
  pads would replace both the breakout and the carrier.
