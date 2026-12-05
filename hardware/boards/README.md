# Board reference sheets

One sheet per physical PCB — the working documents for KiCad. Each contains the
board's role, connector pinouts, reference sub-circuits with sourced component values,
a per-board BOM **with designators**, and a bring-up checklist.

| Sheet | Board | Where it lives |
|---|---|---|
| [board-a-core.md](board-a-core.md) | **A — core** | sealed box under the Stevenson screen |
| [board-b-environment.md](board-b-environment.md) | **B — environment** | inside the Stevenson screen |
| [board-d-wind.md](board-d-wind.md) | **D — wind interface** | masthead junction |
| [coordinator-board.md](coordinator-board.md) | **Coordinator carrier** | the gateway box indoors (started 2026-11-20) |

**Bench guides** (print them; built by the scripts in `guides/`; `python3 guides/build.py --all`
rebuilds every bring-up PDF):

- [board-a-bringup.pdf](board-a-bringup.pdf) — Board A rev0 assembly (solder paste on a hot
  plate, in a left and a right zone) and bring-up, from [board-a-bringup.md](board-a-bringup.md)
  (`python3 guides/build.py board-a-bringup`).
- [board-a-solder-sheet.pdf](board-a-solder-sheet.pdf) — Board A assembly tracker for four
  boards in the same passes, with a part map and the zone line, generated from the EasyEDA
  BOM and pick-and-place (`python3 guides/board_a_solder_sheet.py`).
- [board-b-bringup.pdf](board-b-bringup.pdf) — Board B rev0 solder, bring-up and test.
- [coordinator-bringup.pdf](coordinator-bringup.pdf) — coordinator carrier solder, bring-up
  and test, from [coordinator-bringup.md](coordinator-bringup.md).

**Forward-looking:**

- [board-a-rev2-brainstorm.md](board-a-rev2-brainstorm.md) — open debate on the next core
  board (power topology, solar-vs-primary cell, cold-climate strategy). Argument, not
  specification; rev 0 stays the source of truth until something there is decided.
- [board-c-sky-brainstorm.md](board-c-sky-brainstorm.md) — **C, the eye**: camera hardware,
  what pixels actually cost on the mesh at each of the E220's six air rates (and the one
  narrow mode where sending them works), the window and heater that decide image quality,
  and a ranked, sceptical account of what sky imagery is worth to a forecast.

- [board-c-eye-lte.md](board-c-eye-lte.md) — **C rev 0, the eye with LTE** (design started
  2026-12-01, todo #36): ESP32-S3 + OV5640 with manual exposure (metered by the sensor itself,
  no separate light meter) + EG800AK, deep sleep between batched uploads, ~58 mAh/day, 2020
  mount, powered from Board A or its own LiFePO4 cell.

- [ultrasonic-wind-proposal.md](ultrasonic-wind-proposal.md) — **funding proposal**, parked
  until someone funds it: a no-moving-parts wind sensor (TDC1000 + TDC7200 + ATtiny3226,
  four sealed 40 kHz probes over a printed reflector) on the I2C bus. Three stage-gated
  asks (~$190–215 in parts and shipping + duty), signal budget, datasheet gotchas, bench plan, and the
  unordered LCSC cart. Todo #35.

(The rain gauge is a bare reed switch and has no PCB.)

**Workflow:** these sheets are the source of truth for *intent*; the KiCad projects are
the source of truth for *implementation*. After each layout pass, export the KiCad BOM
back and reconcile — designators here are proposals until then. Values marked
**[verify]** must be checked against the named datasheet or on the bench before
ordering; everything else carries its source inline.

System-wide context: [../architecture.md](../architecture.md) (esp. §3 power gating,
§6 interconnect, §8 layout notes) · [../BOM.md](../BOM.md) (sourcing + pricing).
