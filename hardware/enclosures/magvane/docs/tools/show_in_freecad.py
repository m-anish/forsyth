"""Open out/magvane.FCStd in a running FreeCAD and colour-code every part.

build.py saves the document headless, so it opens with every object hidden and
grey. Run this in FreeCAD's Python console (View > Panels > Python console):

    p = "<repo>/hardware/enclosures/magvane/docs/tools/show_in_freecad.py"
    exec(open(p).read(), {"__file__": p, "__name__": "__main__"})

The housing and lid are see-through so the sensor stack shows; set
SECTION = True below to cut away the +X half as well.
"""
import os

import FreeCAD as App
import FreeCADGui as Gui

SECTION = False

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.normpath(os.path.join(HERE, "..", "..", "out", "magvane.FCStd"))

# name: (r, g, b) 0..255, transparency 0..100
LOOK = {
    "mv_body":           ((200, 200, 205), 70),   # housing: pale grey, see-through
    "mv_lid":            ((160, 165, 175), 55),   # lid and bearing tower
    "tpu_mv_lid_gasket": ((40, 40, 40), 0),       # TPU gasket: black
    "mv_vane_rotor":     ((60, 170, 170), 0),     # vane: teal
    "mv_mag_cap":        ((240, 140, 40), 0),     # magnet cap: orange
    "magnet":            ((215, 35, 35), 0),      # N52 rod magnet: red
    "axle":              ((95, 100, 115), 0),     # 5 mm axle: steel
    "bearing_1":         ((225, 225, 230), 0),    # 625ZZ: bright silver
    "bearing_2":         ((225, 225, 230), 0),
    "mv_carrier_2p5":    ((65, 110, 205), 0),     # carrier: blue
    "breakout":          ((40, 150, 60), 0),      # 7Semi board: green
    "tmag5273":          ((15, 15, 15), 0),       # the chip: black
    "jst_header":        ((235, 232, 220), 0),    # JST header: cream
    "jst_plug":          ((250, 200, 80), 0),     # mated plug envelope: yellow
}


def paint(vo, rgb, transparency):
    c = tuple(v / 255.0 for v in rgb)
    try:
        vo.ShapeColor = c
    except Exception:
        pass
    try:                                   # FreeCAD 1.x stores colour as a material
        mats = []
        for m in vo.ShapeAppearance:
            m.DiffuseColor = c
            m.Transparency = transparency / 100.0
            mats.append(m)
        vo.ShapeAppearance = mats
    except Exception:
        pass
    vo.Transparency = transparency


for d in list(App.listDocuments().values()):
    if os.path.normpath(d.FileName) == DOC:
        App.closeDocument(d.Name)
doc = App.openDocument(DOC)
Gui.ActiveDocument = Gui.getDocument(doc.Name)

for o in doc.Objects:
    vo = o.ViewObject
    if vo is None:
        continue
    vo.Visibility = True
    rgb, tr = LOOK.get(o.Name, ((180, 180, 180), 0))
    paint(vo, rgb, tr)
    if SECTION and hasattr(o, "Shape") and o.Name.startswith(("mv_body", "mv_lid", "tpu_")):
        import Part
        half = Part.makeBox(400, 400, 400, App.Vector(0, -200, -100))
        o.Shape = o.Shape.cut(half)

doc.recompute()
view = Gui.ActiveDocument.ActiveView
view.viewIsometric()
Gui.SendMsgToActiveView("ViewFit")
App.Console.PrintMessage("magvane: %d parts shown and coloured\n" % len(doc.Objects))
