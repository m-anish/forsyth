# Enclosures

Mechanical and enclosure design happens in **Onshape** (Anish), not in this repo.

This directory is reserved for:
- links to the Onshape document(s), once they exist
- exported files (STEP / STL / 3MF) for printing and archival

**[station/](station/README.md)** (2026-11-10): a first parametric pass at the whole
outdoor kit on 2020 profile, built as FreeCAD scripts rather than in Onshape: combined
wind kit, tipping-bucket rain gauge, Stevenson screen, core box and solar bracket.
Unprinted; STEP exports in `station/out/step/` import into Onshape.

**[magvane/](magvane/README.md)** (2026-11-23): an experiment, not part of the kit: a
vane-only housing that reads direction with a TMAG5273 on the I2C bus instead of reeds,
built on the station's own bearing tower and vane rotor, with a bench logger and test plan.

The original brief still stands. The leaves will need: a radiation-shielded pocket for the SHTC3/SHT4x,
airflow for the PMS7003, a clear-of-metal zone for the AS3935 and the LoRa antenna, and a
mast mount that survives the subject matter of the project.

**Decided (2026-07-12):** the core box is a **separate sealed enclosure below and offset
from the Stevenson screen** (~30–50 cm, shaded side) — not the screen's floor — so the
board's charging-time dissipation (~0.1–0.3 W) can't plume into the louvre intake.
The box's connector face points down: GX bulkheads (solar GX12-2, rain GX12-3, masthead
GX16-5) + two glands for the fixed screen pigtails (Board B XH-5, PMS XH-4).
See architecture §6 and boards/board-a-core.md §6a.
