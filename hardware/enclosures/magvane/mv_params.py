"""Magnetic vane prototype: every dimension you are meant to change.

All lengths are millimetres, all angles degrees.

This is a stand-alone experiment, not part of the station kit. It shares the
station's bought-in hardware (bearings, M5 shaft screw, PG7 gland, magnets'
neighbours, printer and fits) by importing ../station/params.py, so the
bearing tower in the lid and the vane rotor on top are the reed kit's own.
Nothing here writes back to the station.

Values marked MEASURE are placeholders until the real part is on the bench.
"""
import math

import params as S       # the station's params.py (build.py puts it on sys.path)

# -------------------------------------- 7Semi TMAG5273 breakout (Evelta BO-10158)
# Measured 2026-12-01 from Evelta's photo on a 1 mm grid with 20 mm / 17 mm scale bars
# (30.1 px/mm; read to about 0.1 mm). Check with calipers when the board arrives:
# the chip offset is the number that matters.
#   Board 20.0 x 16.7 mm, side-entry JST PH 4-pin (2.0 mm pitch) on one 16.7 mm edge.
#   The chip (SOT-23-6, marked "52A1") sits at the far end from the JST, on the
#   board's centre line, between two plated holes (about M2) 6.2 mm either side of it.
#   On the board: two 2.2 k pull-ups ("222"), a PWR LED with a 1 k ("01B"), a 10 k
#   ("01C"), one cap. No LDO: VIN goes straight to the chip, so feed it 3.3 V only.
brk_w = 16.7             # board edge along X (kit frame), mm
brk_l = 20.0             # board edge along Y; the JST header is on the +Y edge
brk_t = 1.6
brk_chip_dx = 0.0        # chip centre minus board centre, X (on the centre line)
brk_chip_dy = -7.6       # chip centre minus board centre, Y: 7.6 mm away from the JST end
brk_chip_h = 1.45        # SOT-23-6 (DBV) body height above the board, datasheet max
tmag_die_depth = 0.65    # Hall plate below the top of the package (estimate, for the field figure)
brk_under = 1.5          # relief under the board for solder joints and back-side parts
brk_lip = 1.2            # rim the board rests on round that relief
brk_plug_w = 13.0        # notch for the JST header (12.4 wide) and its cable, toward the gland
brk_plug_out = 5.0       # mated plug plus wire bend past the board's JST edge. MEASURE
brk_hole_dx = 6.2        # the two holes, either side of the chip along X (chip-relative)
brk_hole_d = 2.2         # hole bore. MEASURE (ring OD about 3.3)
peg_fit = 0.3            # printed peg is this much under the hole
peg_proud = 0.8          # peg tip above the board top: melt it over with an iron, or a dot of CA

# --------------------------------------------------------------- magnet ---
# A rod magnetised along its length (poles on the round ends), lying flat across
# the axis under the screw head: under its middle the field lies flat and turns
# with the vane. Magneticks "4 x 10mm" N52 (diameter x length), ordered 2026-11-23.
# Check before fitting: a compass should flip between the two ends, not along the sides.
rod_d = 4.0
rod_l = 10.0
rod_br = 1.43            # remanence, tesla (N52 ~1.42-1.47); only feeds the field estimate
mag_fit = 0.15           # added to the groove: push in, then a drop of CA or epoxy
cap_wall = 1.6           # round the screw head
cap_end = 1.0            # closes the groove's ends, so the rod cannot slide out sideways
cap_floor = 1.0          # plastic between the rod and the screw head: the steel head
                         # pulls flux away from the chip, and distance weakens that
cap_fit = 0.05           # added to the screw head diameter: slide on, glue
cap_short = 0.6          # cap stops this far below the head's top, clear of the shim

# ------------------------------------------------------------ air gaps ---
# One carrier is printed per value: the experiment is how angle error and field
# strength change with the gap. Magnet face to the top of the chip package.
air_gaps = (1.5, 2.5, 3.5)
min_carrier_h = 5.0      # thinnest carrier worth printing (it holds the board pocket)

# ------------------------------------------------------------- housing ---
mv_r_in = 28.0           # cavity radius: the chip is 7.6 mm off the board's centre, so the
                         # board reaches 17.6 mm toward the gland and the plug needs room
                         # past that before the locknut (was 24 with a placeholder board)
mv_ear_angles = (30.0, 150.0, 270.0)   # lid screws, clear of the foot tabs and the gland
mv_gland_angle = 90.0    # cable gland on +Y, across the profile the foot sits on
gland_keepout = 5.0      # locknut plus thread inside the wall at the gland: the carrier stops short
key_w = 3.0              # rib on the cavity wall (at -Y) that keys the carrier's rotation
key_d = 1.5

# ---------------------------------------------------------------- foot ---
# The housing stands on top of a horizontal 2020 (or a bench), profile along X,
# so the vane swings clear of everything. Two M5 into T-nuts, slotted for slack.
foot_t = 5.0
foot_w = S.profile
foot_reach = 15.0        # how far each tab runs past the wall
foot_slot = 5.0          # slot length (centre to centre) for the M5

# ---------------------------------------------------------------- dial ---
# 16 ticks engraved on the lid top, and a pointer on the vane rotor's flange
# that reads them at lid height (little parallax). North arrow at -X: the rotor's
# nose points -X at zero rotation, so a vane at rest in the model reads N.
tick_w = 0.8
tick_depth = 0.6
pointer_len = 1.8        # how far the pointer reaches past the rotor flange


# ============================================================ DERIVED =====
def _derive():
    g = globals()
    g["r_out"] = mv_r_in + S.wall
    g["ear_r"] = r_out + 2.5
    g["lid_r"] = r_out + 2.0
    g["gland_z"] = S.wind_floor + 1.0 + S.gland_nut_r
    g["gland_pad_w"] = S.gland_nut_r + 2.0
    # the stack under the lid, measured down from its underside
    g["groove_h"] = rod_d + mag_fit + 0.05                  # cap bottom to the groove's roof
    g["cap_od"] = max(S.shaft_head_d + 2 * cap_wall, rod_l + mag_fit + 2 * cap_end)
    g["cap_h"] = groove_h + cap_floor + S.shaft_head_h - cap_short
    g["drop_to_head"] = S.shim_h + S.shaft_head_h          # lid underside to head bottom
    g["drop_to_mag"] = drop_to_head + cap_floor + groove_h  # ... to the rod's underside
    above_board = brk_chip_h + max(air_gaps) + drop_to_mag
    need_stack = S.wind_floor + min_carrier_h + above_board - S.wind_gasket_t
    need_gland = gland_z + gland_pad_w
    g["body_h"] = round(max(need_stack, need_gland) + 0.05, 1)
    g["z_lid"] = body_h + S.wind_gasket_t                  # underside of the lid
    g["z_head"] = z_lid - drop_to_head
    g["z_mag"] = z_lid - drop_to_mag                       # magnet face (cap bottom)
    g["flat_y"] = mv_r_in - gland_keepout                  # carrier's flat, gland side
    g["tick_r0"] = S.vane_flange_r + pointer_len + 0.4
    g["tick_r1"] = lid_r - 1.5


def chip_top(gap):
    return z_mag - gap


def board_top(gap):
    return chip_top(gap) - brk_chip_h


def carrier_h(gap):
    return board_top(gap) - S.wind_floor


def field_mt(gap, n=40):
    """In-plane field on the axis below the rod's middle, from the surface charge on
    its two end faces (+/-Br/mu0, discs of radius rod_d/2 at x = +/-rod_l/2), summed
    on an n x n grid. Agrees with a numpy model to 0.1 mT. Ignores the steel screw
    head above the rod, which is what the bench measures."""
    a, h = rod_d / 2.0, rod_l / 2.0
    zc = gap + tmag_die_depth + a          # rod axis above the Hall plate
    step = 2.0 * a / n
    bx = 0.0
    for i in range(n):
        y = -a + (i + 0.5) * step
        for j in range(n):
            z = -a + (j + 0.5) * step
            if y * y + z * z > a * a:
                continue
            r3 = (h * h + y * y + (zc + z) ** 2) ** 1.5
            bx += 2.0 * h / r3                 # both faces add along x at the midpoint
    return 1000.0 * rod_br / (4.0 * math.pi) * bx * step * step


def validate():
    problems = []

    def need(ok, msg):
        if not ok:
            problems.append(msg)

    half_x = brk_w / 2 + abs(brk_chip_dx) + 0.3
    y_plug = brk_l / 2 - brk_chip_dy + 0.15           # JST edge of the board, kit +Y
    y_back = brk_l / 2 + brk_chip_dy + 0.15           # far edge, toward the key rib at -Y
    need(math.hypot(half_x, y_plug) <= mv_r_in - S.fit_slide - 0.8,
         "breakout corners hit the cavity wall; raise mv_r_in or check brk_w/brk_l")
    need(y_plug + brk_plug_out <= flat_y,
         "no room for the JST plug before the gland's locknut; raise mv_r_in")
    need(y_back <= mv_r_in - key_d - 1.5,
         "breakout runs into the key rib at -Y; raise mv_r_in")
    need(brk_hole_dx + brk_hole_d / 2 + 0.6 <= brk_w / 2,
         "locating holes run off the board; check brk_hole_dx")
    need(peg_proud <= brk_chip_h + min(air_gaps) - 0.8,     # pegs sit under the cap's sweep
         "locating peg tips would reach the magnet cap; lower peg_proud")
    for gap in air_gaps:
        need(carrier_h(gap) >= min_carrier_h - 0.01,
             f"carrier for the {gap} mm gap is only {carrier_h(gap):.1f} mm")
        need(carrier_h(gap) >= brk_t + brk_under + 1.0,
             f"carrier for the {gap} mm gap has no floor under the board relief")
    need(tick_r1 - tick_r0 >= 3.0, "no room on the lid for the dial ticks; raise mv_r_in")
    need(S.vane_tail - S.vane_fin_len >= ear_r + S.wind_ear_d / 2 + 6.0,
         "vane fin would strike the lid ears")
    need(rod_d + 2.0 <= cap_od, "rod is too fat for the cap")
    need(cap_od / 2 + 2.0 <= mv_r_in, "magnet cap would rub the cavity wall")
    need(min(air_gaps) > 0.5, "an air gap under 0.5 mm leaves nothing for wobble")
    return problems


def apply(**kw):
    """What-if overrides (MV_SET=...), then re-derive."""
    g = globals()
    for k, v in kw.items():
        if k not in g:
            raise KeyError(k)
        g[k] = v
    _derive()


_derive()
