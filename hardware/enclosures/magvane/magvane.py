"""Magnetic vane prototype: a vane-only housing with a TMAG5273 on the axis.

Every part is returned in its PRINT orientation (z = 0 on the bed).
place() puts them together in the kit frame: rotor axis on Z, z = 0 at the
underside of the housing floor, foot tabs along +/-X, gland on +Y.

The lid's bearing tower and the vane rotor come from ../station/wind.py, so
the rotor that turns here is the reed kit's rotor (plus a dial pointer). Its
radial magnet pocket stays empty: the sensing magnet sits on the axis, in a cap
on the shaft screw's head.
"""
import params as S
import mv_params as M
import wind
from lib import *


def _ear_xy():
    return [pol(M.ear_r, a)[:2] for a in M.mv_ear_angles]


# ---------------------------------------------------------------- housing ---
def body():
    h = M.body_h
    ro, ri = M.r_out, M.mv_r_in
    shell = [cyl(2 * ro, h)]
    shell += [cyl(S.wind_ear_d, h, (x, y, 0)) for x, y in _ear_xy()]
    for sx in (1, -1):                                       # foot tabs along the profile
        x0, x1 = sorted((sx * (ro - 4.0), sx * (ro + M.foot_reach)))
        shell.append(box(x0, x1, -M.foot_w / 2, M.foot_w / 2, 0, M.foot_t))
    gz, pw = M.gland_z, M.gland_pad_w
    shell.append(rz(box(ro - 2.0, ro + 2.5, -pw, pw, 0, gz + pw), M.mv_gland_angle))
    s = fuse(shell)

    cuts = [cyl(2 * ri, h, (0, 0, S.wind_floor))]
    for x, y in _ear_xy():
        d = S.m3_insert_l + 1.0
        cuts.append(cyl(S.m3_insert_d, d + 0.01, (x, y, h - d)))
    cx = ro + M.foot_reach / 2 + 0.5
    for sx in (1, -1):
        cuts.append(obround(S.m5_clear, M.foot_slot, M.foot_t + 1, (sx * cx, 0, -0.5)))
    # PG7 gland, same seat as the station's wind housing: a flat inside for the
    # locknut, its roof at 45 deg running out past the rim so it prints unsupported
    a = M.mv_gland_angle
    cuts.append(rz(teardrop(S.gland_d, 14, (ri - 4, 0, gz), "x"), a))
    xs = ro + 2.5 - S.gland_wall
    sr = S.gland_nut_r + 0.5
    d = h + 2.0 - (gz + sr)
    seat = prism([(xs - 14, gz - sr), (xs, gz - sr), (xs, gz + sr), (xs - d, gz + sr + d),
                  (xs - 14, gz + sr + d)], 2 * sr, "xz", -sr)
    cuts.append(rz(seat, a))
    cuts.append(cyl(2.5, S.wind_floor + 1, pol(ri - 3.0, a, -0.5)))     # drain, under the gland
    s = cut(s, cuts)
    # key rib at -Y: the carrier's notch rides on it, so the sensor's X axis is fixed
    rib_top = S.wind_floor + min(M.carrier_h(g) for g in M.air_gaps) - 0.5
    rib = box(-M.key_w / 2, M.key_w / 2, -ri - 0.5, -ri + M.key_d, S.wind_floor - 0.01, rib_top)
    return clean(s.fuse(rib))


def lid():
    t = S.wind_lid_t
    parts = [cyl(2 * M.lid_r, t)]
    parts += [cyl(S.wind_ear_d + 2, t, (x, y, 0)) for x, y in _ear_xy()]
    parts.append(cyl(S.tower_od, S.tower_h))
    s = fuse(parts)
    cuts = wind._tower_cuts(0.0)
    cuts += [cyl(S.m3_clear, t + 1, (x, y, -0.5)) for x, y in _ear_xy()]
    r0, r1 = M.tick_r0, M.tick_r1
    z0 = t - M.tick_depth
    for i in range(16):
        ang = 180.0 + i * 22.5
        if i == 0:                                           # north: an arrowhead
            cuts.append(rz(prism([(r0, -2.0), (r0, 2.0), (r1, 0)], M.tick_depth + 0.01,
                                 "xy", z0), ang))
        else:
            rr = r0 if i % 4 == 0 else (r0 + r1) / 2        # cardinals run full length
            cuts.append(rz(box(rr, r1, -M.tick_w / 2, M.tick_w / 2, z0, t + 0.01), ang))
    return cut(s, cuts)


def lid_gasket():
    """TPU gasket between the housing rim and the lid. Print flat, 100 % infill."""
    t = S.wind_gasket_t
    parts = [tube(2 * M.r_out, 2 * (M.mv_r_in + 0.2), t)]
    parts += [cyl(S.wind_ear_d, t, (x, y, 0)) for x, y in _ear_xy()]
    s = fuse(parts)
    return cut(s, [cyl(S.m3_clear, t + 1, (x, y, -0.5)) for x, y in _ear_xy()]
               + [cyl(2 * (M.mv_r_in + 0.2), t + 1, (0, 0, -0.5))])


# ------------------------------------------------------------ sensor side ---
def carrier(gap):
    """Holds the breakout so its chip sits on the axis, `gap` below the magnet."""
    H = M.carrier_h(gap)
    R = M.mv_r_in - S.fit_slide
    s = cyl(2 * R, H)
    cl = 0.15
    cx, cy = -M.brk_chip_dx, -M.brk_chip_dy                  # board centre puts the chip on axis
    w2, l2 = M.brk_w / 2 + cl, M.brk_l / 2 + cl
    lip = M.brk_lip
    zb = H - M.brk_t
    k = M.key_w / 2 + S.fit_slide
    cuts = [
        box(-R - 1, R + 1, M.flat_y, R + 1, -1, H + 1),      # flat clear of the locknut
        box(-k, k, -R - 1, -R + M.key_d + S.fit_slide, -1, H + 1),   # key notch
        box(cx - w2, cx + w2, cy - l2, cy + l2, zb, H + 1),  # board pocket
        box(cx - w2 + lip, cx + w2 - lip, cy - l2 + lip, cy + l2 - lip, zb - M.brk_under, H + 1),
        box(cx - M.brk_plug_w / 2, cx + M.brk_plug_w / 2, cy + l2 - lip, R + 1,
            zb - M.brk_under, H + 1),                        # plug and cable out toward the gland
    ]
    s = cut(s, cuts)
    # two pegs up through the board's holes, either side of the chip: they set the
    # chip on the axis, so the pocket only has to be roughly right
    pd = M.brk_hole_d - M.peg_fit
    z0 = zb - M.brk_under - 0.01
    pegs = [cyl(pd, M.brk_under + M.brk_t + M.peg_proud + 0.01, (sx * M.brk_hole_dx, 0, z0))
            for sx in (1, -1)]
    s = s.fuse(pegs)
    cuts = []
    label = text_solid("%.1f" % gap, 4.0, 0.6, S.label_font)
    if label is not None:
        ly = (cy - l2 + (-R + M.key_d + S.fit_slide)) / 2
        if ly + 2.5 < cy - l2 - 0.8:
            cuts.append(mv(label, 0, ly, H - 0.6))
    return clean(cut(s, cuts)) if cuts else clean(s)


def mag_cap():
    """Slides over the shaft screw's head. The rod lies in a groove across its open
    underside, along X, its middle on the axis and its underside flush with the cap.
    Printed groove down: the groove's teardrop roof needs no support."""
    od = M.cap_od
    hh = S.shaft_head_h - M.cap_short
    d = M.rod_d + M.mag_fit
    L = M.rod_l + M.mag_fit
    zc = M.rod_d / 2                                          # rod axis above the cap's underside
    s = cyl(od, M.cap_h)
    cuts = [teardrop(d, L, (-L / 2, 0, zc), "x"),
            box(-L / 2, L / 2, -d / 2, d / 2, -0.01, zc),     # open below the rod's axis
            cyl(S.shaft_head_d + M.cap_fit, hh + 0.01, (0, 0, M.groove_h + M.cap_floor))]
    # rim notch on the groove's line, at the top: point it along the vane's spine
    cuts.append(box(od / 2 - 0.6, od / 2 + 1, -0.5, 0.5, M.cap_h - 1.0, M.cap_h + 0.01))
    return cut(s, cuts)


# ------------------------------------------------------------- vane rotor ---
def vane_rotor_use():
    """The station's vane rotor plus a pointer on its flange, nose side (-X)."""
    s = wind.vane_rotor_use()
    rf = S.vane_flange_r
    g = S.rotor_gap
    tip = rf + M.pointer_len
    run = M.pointer_len + 1.5
    plan = prism([(-(rf - 1.5), -1.8), (-(rf - 1.5), 1.8), (-tip, 0)], run + 1.0, "xy", g)
    # top slopes at 45 deg in use: the rotor prints upside down, so that slope is
    # the pointer's underside on the printer and needs no support
    wedge = prism([(-(rf - 1.5), g), (-tip, g), (-tip, g + 0.4), (-(rf - 1.5), g + 0.4 + run)],
                  4.0, "xz", -2.0)
    return clean(s.fuse(plan.common(wedge)))


def vane_rotor():
    """Printed upside down: the flat top of the spine and fin sits on the bed."""
    return flip(vane_rotor_use())


# ---------------------------------------------------------------- assembly ---
def parts():
    p = {
        "mv_body": body(),
        "mv_lid": lid(),
        "tpu_mv_lid_gasket": lid_gasket(),
        "mv_mag_cap": mag_cap(),
        "mv_spacer": wind.spacer(),
        "mv_shim": wind.shim(),
        "mv_vane_rotor": vane_rotor(),
    }
    for gap in M.air_gaps:
        p["mv_carrier_%s" % str(gap).replace(".", "p")] = carrier(gap)
    return p


def nominal_gap():
    gaps = sorted(M.air_gaps)
    return gaps[len(gaps) // 2]


def place(p):
    """[(name, shape)] in the kit frame. Only the nominal-gap carrier is placed."""
    zl = M.z_lid
    gap = nominal_gap()
    key = "mv_carrier_%s" % str(gap).replace(".", "p")
    return [
        ("mv_body", p["mv_body"]),
        ("tpu_mv_lid_gasket", mv(p["tpu_mv_lid_gasket"], 0, 0, M.body_h)),
        ("mv_lid", mv(p["mv_lid"], 0, 0, zl)),
        ("mv_vane_rotor", mv(vane_rotor_use(), 0, 0, zl + S.wind_lid_t)),
        ("mv_shim", mv(p["mv_shim"], 0, 0, zl - S.shim_h)),
        ("mv_spacer", mv(p["mv_spacer"], 0, 0, zl + S.brg_w)),
        ("mv_mag_cap", mv(p["mv_mag_cap"], 0, 0, M.z_mag)),
        (key, mv(p[key], 0, 0, S.wind_floor)),
    ]


def reference(gap=None):
    """Bought-in parts in place: bearings, shaft screw, magnet, breakout and chip."""
    gap = nominal_gap() if gap is None else gap
    zl = M.z_lid
    bt = M.board_top(gap)
    ref = [("bearing_%d" % (i + 1), tube(S.brg_od, S.brg_id, S.brg_w, (0, 0, z)))
           for i, z in enumerate((zl, zl + S.brg_w + S.brg_sep))]
    ref.append(("shaft_head", cyl(S.shaft_head_d, S.shaft_head_h, (0, 0, M.z_head))))
    ref.append(("shaft", cyl(S.brg_id, S.shaft_len, (0, 0, zl - S.shim_h))))
    ref.append(("magnet", cyl(M.rod_d, M.rod_l, (-M.rod_l / 2, 0, M.z_mag + M.rod_d / 2),
                              (1, 0, 0))))
    cx, cy = -M.brk_chip_dx, -M.brk_chip_dy
    board = box(cx - M.brk_w / 2, cx + M.brk_w / 2, cy - M.brk_l / 2,
                cy + M.brk_l / 2, bt - M.brk_t, bt)
    board = cut(board, [cyl(M.brk_hole_d, M.brk_t + 1, (sx * M.brk_hole_dx, 0, bt - M.brk_t - 0.5))
                        for sx in (1, -1)])
    ref.append(("breakout", board))
    ref.append(("tmag5273", box(-1.45, 1.45, -0.8, 0.8, bt, bt + M.brk_chip_h)))
    # side-entry JST PH 4-pin on the +Y edge (12.4 wide, 7.9 deep, about 6 tall) and the
    # mated plug's envelope past the edge; keeps the build's clash check honest
    ye = cy + M.brk_l / 2
    ref.append(("jst_header", box(cx - 6.2, cx + 6.2, ye - 7.9, ye, bt, bt + 6.0)))
    ref.append(("jst_plug", box(cx - 5.0, cx + 5.0, ye + 0.01, ye + M.brk_plug_out, bt + 0.5, bt + 5.5)))
    return ref
