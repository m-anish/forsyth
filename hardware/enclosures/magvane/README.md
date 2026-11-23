# Magnetic vane prototype (TMAG5273)

A stand-alone experiment: a wind vane that reads direction from a
TMAG5273 3D Hall sensor under a rod magnet lying across the axis, instead of the reed ring
and resistor ladder. It is **not part of the station kit**. The reed vanes in
[`../station`](../station/README.md) are what gets built; this is here to find
out whether a magnetic vane is worth a future revision.

**Status (2026-11-23): first design pass. Every part passes the build checks
and nothing collides, but nothing has been printed or bench-tested, and the
breakout's dimensions are placeholders.**

![section](docs/magvane-section.png)

*Half section through the axis. The 4 × 10 mm rod magnet (red) lies in a groove
across a printed cap (orange) on the shaft screw's head. The TMAG5273 (black) is
on the breakout (green) in the carrier (blue), 2.5 mm below the rod.*

![overview](docs/magvane-iso.png)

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
changes them. That gives this prototype the **same bearings, shaft screw,
bearing tower and vane rotor** as the reed kit, so the two vanes are
mechanically identical apart from how they sense. The rotor here adds a
small pointer on its flange for the lid dial. Its radial magnet pocket stays
empty.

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
- **Magnet cap (`mv_mag_cap`):** slides over the shaft screw's head. The
  rod lies in a groove across its underside, its middle on the axis and its
  underside flush with the cap. Glue both.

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

## Measure these before printing

The 7Semi breakout (Evelta BO-10158) has no published drawing. Set these in
[`mv_params.py`](mv_params.py) from the real board, then rebuild:

- **`brk_w`, `brk_l`:** board size. The JST plug edge goes on +Y, toward the
  gland.
- **`brk_chip_dx`, `brk_chip_dy`:** where the chip sits relative to the board
  centre. This is what puts the chip on the axis. The model says 0.5 mm off
  costs under half a degree, so measure to about 0.2 mm; `cal()` shows any
  big miss as a swing in |B| round the turn.
- **Tall parts near the chip:** the cap sweeps a 6.1 mm radius only 1.5 mm
  above the chip on the thinnest gap. The JST plug or anything else taller
  than the chip package must sit outside about 7 mm from the chip. Nothing
  models those parts, so check this by eye.
- **Check the board for three parts:**
  - A **power LED** would burn about 1 mA. Remove it.
  - An **LDO** would add quiescent current. Note it, and bypass it if you can.
  - **Pull-ups:** note their value. On the station bus they sit in parallel
    with Board B's 10 k.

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
- M5 × 40 part-threaded SHCS in **A2 stainless**, and an M5 nut. A plain
  steel head above the rod changes the field; stainless keeps that small
  and repeatable.
- 4 mm × 10 mm N52 rod magnet, poles on the ends (Magneticks "4 x 10mm",
  ₹399 for 30). N52 is usually rated to 80 °C, so keep the cap light-coloured.
- The breakout, or a bare TMAG5273**A1**QDBVR (Evelta, about ₹46). The A1
  variant sits at I2C address 0x35. The D1 variant is 0x44, which clashes with
  Board B's SHT4x.
- PG7 gland
- 3 × M3 heat-set inserts and screws
- 2 × M5 button heads and T-nuts

## Assembly

Follow the station guide's vane steps for the lid, bearings, shim, spacer,
shaft screw and rotor. The differences:

1. **Rod into the cap.** Press the rod into the groove until it sits flush
   with the cap's underside, centred end to end, and fix it with CA or epoxy.
   The groove's ends hold it if the glue lets go.
2. **Cap onto the screw head.** Before the screw goes up through the lid,
   slide the cap onto the head and glue it. The rim notch marks the groove's
   line: point it along the vane's spine, so the rod lies along the vane and
   the north offset stays small. `cal()` takes out whatever is left.
3. **Gland and cable.** Fit the gland and its locknut before the carrier.
   Bring the 4-core cable in and plug it into the breakout.
4. **Breakout into the carrier.** Seat the breakout in its pocket, JST edge
   toward the gland. Hold it with a dot of hot glue at two corners, not over
   the chip.
5. **Carrier into the housing.** Drop it in with its notch on the rib, then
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
     rod). The difference is the steel screw head's effect.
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

- How much does the steel screw head shift and shape the field? It is
  just above the rod, so it turns with it. That should cost a fixed offset,
  not a varying error, but the bench decides.
- How much do rods vary from one to the next? Run `cal()` with two or three
  rods in the same cap and carrier: the spread in |B| shows it.
- If this goes into a revision, a small round PCB with the bare chip, two
  JST-SH connectors (bus in and out to the sky pod) and the anemometer reed
  pads would replace both the breakout and the carrier.
