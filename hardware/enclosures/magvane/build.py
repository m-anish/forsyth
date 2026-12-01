"""Regenerate every printed part of the magnetic vane prototype.

    ./build.sh            (or: freecadcmd build.py, run from this directory)

Writes, under out/:
    step/<part>.step     exact geometry
    print/<part>.3mf     meshes already lying in their print orientation
    magvane.FCStd        everything in place, bought-in parts included
    report.md            sizes, printability, the sensor stack and field estimates
    parts.json           parts list for the print tracker

Shares lib.py, params.py and wind.py with ../station (imported, never changed).
Fails if mv_params.validate() objects, if any part is not one valid solid on
the bed that fits the printer, or if placed parts collide.

What-if runs: MV_SET="name=value,..." overrides mv_params for one build;
MV_CHECK=1 runs every check and writes nothing.
"""
import json
import math
import os
import sys

HERE = os.environ.get("MV_DIR") or os.getcwd()
STATION = os.path.normpath(os.path.join(HERE, "..", "station"))
sys.path.insert(0, HERE)
sys.path.insert(1, STATION)

import FreeCAD as App  # noqa: E402
import MeshPart  # noqa: E402

import params as S  # noqa: E402
import mv_params as M  # noqa: E402

_over = {}
for _kv in filter(None, os.environ.get("MV_SET", "").split(",")):
    _k, _v = _kv.split("=")
    _over[_k.strip()] = float(_v)
if _over:
    M.apply(**_over)
CHECK_ONLY = bool(os.environ.get("MV_CHECK"))

from lib import *  # noqa: E402,F401,F403
import magvane  # noqa: E402

OVERHANG_COS = math.cos(math.radians(45.0)) + 0.02
CLASH_MM3 = 0.5
ASA_DENSITY = 1.07


def log(msg):
    print(msg)
    sys.stdout.flush()


def mesh_of(shape):
    return MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.01,
                                  AngularDeflection=math.radians(2.0), Relative=False)


def overhang(mesh):
    """Down-facing area (mm2) shallower than 45 deg and not on the bed."""
    total = 0.0
    for f in mesh.Facets:
        if f.Normal.z < -OVERHANG_COS and min(p[2] for p in f.Points) > 0.25:
            total += f.Area
    return total


def fits_bed(bb):
    bx, by = S.bed_x - 2 * S.bed_margin, S.bed_y - 2 * S.bed_margin
    lo, hi = sorted((bb.XLength, bb.YLength))
    if bb.ZLength > S.bed_z - S.bed_margin:
        return False, "too tall"
    if hi <= bx and lo <= by:
        return True, "flat"
    if (hi + lo) / math.sqrt(2.0) <= min(bx, by):
        return True, "diagonal"
    return False, "too big"


def steady_zip(path):
    """Fixed timestamps and order, so an unchanged mesh gives unchanged bytes."""
    import zipfile
    with zipfile.ZipFile(path) as z:
        entries = [(i.filename, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for fn, data in sorted(entries):
            info = zipfile.ZipInfo(fn, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)


def main():
    problems = M.validate()
    if problems:
        log("PARAMETER CHECK FAILED - nothing was built:")
        for p in problems:
            log("  - " + p)
        return 2

    out = os.path.join(HERE, "out")
    for sub in ("step", "print"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)

    log("building magvane ...")
    parts = magvane.parts()
    rows, failed = [], []
    for name in sorted(parts):
        s = parts[name]
        bb = bbox(s)
        notes = []
        if not s.isValid():
            notes.append("INVALID SHAPE")
        if len(s.Solids) != 1:
            notes.append("%d solids" % len(s.Solids))
        if abs(bb.ZMin) > 0.02:
            notes.append("not on bed (zmin %.2f)" % bb.ZMin)
        ok, how = fits_bed(bb)
        if not ok:
            notes.append(how)
        m = mesh_of(s)
        if not m.isSolid():
            notes.append("mesh not watertight")
        oh = overhang(m)
        if not CHECK_ONLY:
            s.exportStep(os.path.join(out, "step", name + ".step"))
            m.write(os.path.join(out, "print", name + ".3mf"))
            steady_zip(os.path.join(out, "print", name + ".3mf"))
        if notes:
            failed.append((name, notes))
        rows.append((name, bb, s.Volume / 1000.0, oh, notes))
        log("  %-20s %6.1f x %6.1f x %6.1f  %5.1f cm3  overhang %6.1f mm2  %s"
            % (name, bb.XLength, bb.YLength, bb.ZLength, s.Volume / 1000.0, oh,
               "; ".join(notes) or "ok"))

    placed = magvane.place(parts)
    ref = magvane.reference()
    # bearings are left out: the axle and the rotor lip touch them by design
    solid_refs = [r for r in ref if not r[0].startswith("bearing")]
    checked = placed + solid_refs
    clashes = []
    for i in range(len(checked)):
        for j in range(i + 1, len(checked)):
            (na, a), (nb, b) = checked[i], checked[j]
            if na == nb or na.startswith("tpu_") or nb.startswith("tpu_"):
                continue
            if not bbox(a).intersect(bbox(b)):
                continue
            v = a.common(b).Volume
            if v > CLASH_MM3:
                clashes.append((na, nb, v))
                log("  CLASH %s / %s: %.1f mm3" % (na, nb, v))
    if clashes:
        failed.append(("assembly", ["%s hits %s" % (a, b) for a, b, _ in clashes]))

    # the magnet must turn clear of the chip, and the cap clear of everything under the lid
    gap_ok = all(M.chip_top(g) < M.z_mag - 0.4 for g in M.air_gaps)
    if not gap_ok:
        failed.append(("stack", ["magnet within 0.4 mm of a chip"]))

    vr = magvane.vane_rotor_use()
    cg = vr.CenterOfGravity
    mass = vr.Volume / 1000.0 * ASA_DENSITY
    slot_x = S.vane_nose - 17.0
    ballast = mass * cg.x / slot_x if cg.x > 0 else 0.0

    if CHECK_ONLY:
        log("check-only run%s: no files written" % (" with " + str(_over) if _over else ""))
        for name, notes in failed:
            log("  FAILED %s: %s" % (name, "; ".join(notes)))
        return 1 if failed else 0

    doc = App.newDocument("magvane")
    for name, s in placed + ref:
        o = doc.addObject("Part::Feature", name)
        o.Shape = s
    doc.recompute()
    doc.saveAs(os.path.join(out, "magvane.FCStd"))

    manifest = {"project": "forsyth-magvane",
                "note": "generated by build.py; one prototype, one carrier per air gap",
                "parts": [{"name": n, "file": "print/%s.3mf" % n, "qty": 1,
                           "material": "TPU" if n.startswith("tpu_") else "ASA",
                           "color": "tpu" if n.startswith("tpu_")
                           else ("accent" if n.startswith("mv_vane") else "white")}
                          for n, _bb, _v, _oh, _notes in rows]}
    with open(os.path.join(out, "parts.json"), "w") as f:
        json.dump(manifest, f, indent=1)

    with open(os.path.join(out, "report.md"), "w") as f:
        f.write("# Magnetic vane prototype: build report\n\n")
        f.write("Generated by build.py from mv_params.py and ../station/params.py. "
                "Do not edit by hand.\n\n")
        f.write("## Printed parts\n\nSizes in print orientation. Mass is solid ASA.\n\n")
        f.write("| part | x | y | z (mm) | g solid | overhang mm2 | checks |\n|---|---|---|---|---|---|---|\n")
        for name, bb, vol, oh, notes in rows:
            dens = 1.21 if name.startswith("tpu_") else ASA_DENSITY
            f.write("| %s | %.1f | %.1f | %.1f | %.0f | %.0f | %s |\n"
                    % (name, bb.XLength, bb.YLength, bb.ZLength, vol * dens, oh,
                       "; ".join(notes) or "ok"))
        f.write("\nOverhang on `mv_mag_cap` is the flat top of the groove's teardrop roof, "
                "a short bridge.\n\n")
        f.write("## Sensor stack\n\nHeights above the underside of the housing floor.\n\n")
        f.write("| level | z (mm) |\n|---|---|\n")
        f.write("| housing rim | %.2f |\n| lid underside | %.2f |\n" % (M.body_h, M.z_lid))
        f.write("| magnet cap, top (its lip is above) | %.2f |\n| axle, bottom end | %.2f |\n"
                "| magnet face | %.2f |\n" % (M.z_cap_top, M.z_axle, M.z_mag))
        f.write("\n| air gap | carrier height | chip top | board top | field at the Hall plate |\n"
                "|---|---|---|---|---|\n")
        for g in M.air_gaps:
            b = M.field_mt(g)
            rng = "within the 40 mT range" if b < 38 else (
                "use the 80 mT range" if b < 72 else "at the 80 mT limit: may clip")
            f.write("| %.1f mm | %.2f mm | %.2f | %.2f | %.0f mT (%s) |\n"
                    % (g, M.carrier_h(g), M.chip_top(g), M.board_top(g), b, rng))
        f.write("\nThe field is the bare-rod estimate (%g x %g mm, %.2f T remanence, Hall "
                "plate %.2f mm under the package top). The axle's end, %.1f mm above the rod, "
                "changes it a little if the axle is steel; the bench measures the real figure. "
                "Modelled centring error "
                "for a chip 0.5 mm off the axis is under 0.5 deg at every gap.\n\n"
                % (M.rod_d, M.rod_l, M.rod_br, M.tmag_die_depth, M.axle_gap_mag))
        f.write("## Vane balance\n\nRotor %.0f g solid, centre of gravity %.1f mm tailward. "
                "Roughly %.0f g of ballast in the nose slot balances it (solid-part figure; "
                "weigh the real print).\n\n" % (mass, cg.x, ballast))
        f.write("## Bought-in parts\n\n")
        f.write("- 2 x %g x %g x %g bearings (the station's `brg_*`)\n" % (S.brg_id, S.brg_od, S.brg_w))
        f.write("- 1 x %g mm rod, %.1f mm long, as the axle: SS202 hard-chromed (Invento), or EN31 "
                "if that measures loose. Cut square, deburr\n" % (M.axle_d, M.axle_len))
        f.write("- Loctite 641 (bearing retainer) for both inner races; epoxy for the magnet cap\n")
        f.write("- 1 x M3 x %g grub screw and 1 more M3 heat-set insert, in the rotor hub\n" % M.grub_l)
        f.write("- 1 x %g mm dia x %g mm N52 rod magnet, poles on the ends (Magneticks \"4 x 10mm\")\n"
                % (M.rod_d, M.rod_l))
        f.write("- 1 x 7Semi TMAG5273 breakout (Evelta BO-10158), or a bare TMAG5273**A1**QDBVR\n")
        f.write("- 1 x PG7 gland, 3 x M3 x %g heat-set inserts, 3 x M3 x 8 screws\n" % S.m3_insert_l)
        f.write("- 2 x M5 x 10 button head + T-nuts for the 2020 foot\n")
        if failed:
            f.write("\n## FAILED\n\n")
            for name, notes in failed:
                f.write("- %s: %s\n" % (name, "; ".join(notes)))

    log("sensor stack: rim %.1f, magnet face %.2f; carriers %s mm tall"
        % (M.body_h, M.z_mag, ", ".join("%.1f" % M.carrier_h(g) for g in M.air_gaps)))
    log("field estimate: %s" % ", ".join("%.1f mm -> %.0f mT" % (g, M.field_mt(g))
                                         for g in M.air_gaps))
    for name, notes in failed:
        log("  FAILED %s: %s" % (name, "; ".join(notes)))
    return 1 if failed else 0


rc = main()
marker = os.path.join(HERE, "out", "BUILD_FAILED")
if rc:
    os.makedirs(os.path.dirname(marker), exist_ok=True)
    open(marker, "w").write(str(rc))
elif os.path.exists(marker):
    os.remove(marker)
