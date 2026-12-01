"""Slice the assembled prototype for the README's fit-check drawings.

    MV_DIR=$(pwd) OUT=/tmp/sect.json freecadcmd docs/tools/sections.py
    python3 docs/tools/draw_sections.py /tmp/sect.json docs

Top: every part cut 0.8 mm under the board top (the header, plug, chip, cap and
magnet are cut at their own mid-height). Side: the YZ plane through the axis.
Headless, so it needs no FreeCAD GUI; drawing needs Pillow.
"""
import json
import os
import sys

HERE = os.environ["MV_DIR"]
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, "..", "station"))

import FreeCAD as App  # noqa: E402

import mv_params as M  # noqa: E402
import magvane  # noqa: E402

RAISED = ("jst_header", "jst_plug", "tmag5273", "mv_mag_cap", "magnet")


def slice_shape(s, normal, d):
    try:
        wires = s.slice(App.Vector(*normal), d)
    except Exception:
        return []
    return [[[v.x, v.y, v.z] for v in w.discretize(Deflection=0.05)] for w in wires]


placed = magvane.place(magvane.parts()) + magvane.reference()
gap = magvane.nominal_gap()
bt = M.board_top(gap)
top, side = {}, {}
for n, s in placed:
    bb = s.BoundBox
    z = (bb.ZMin + bb.ZMax) / 2 if n in RAISED else bt - 0.8
    top[n] = slice_shape(s, (0, 0, 1), z)
    side[n] = slice_shape(s, (1, 0, 0), 0.01)
json.dump({"top": top, "side": side, "bt": bt, "zmag": M.z_mag, "gap": gap},
          open(os.environ["OUT"], "w"))
