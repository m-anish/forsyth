# Board C rev 0 — the eye, LTE edition

**Status:** design started 2026-12-01, todo [#36](https://todo.starstucklab.com/#36). Nothing
drawn or bought. This sheet turns the open debate in
[board-c-sky-brainstorm.md](board-c-sky-brainstorm.md) into one concrete module, using the
requirements Anish set on 2026-12-01:

1. Mounts on 2020 aluminium profile, in its own enclosure.
2. EG800AK-class LTE module (the 7Semi EG800AK Pico the coordinator already uses).
3. A good daytime sensor with manual exposure control, and a way to meter the light.
4. ESP32-S3 drives the camera and posts photos over mobile data to the Forsyth dashboard.
5. Proper sleep, barely any power: regular photos by day, much sparser at night.
6. Powered either from Board A, or standalone from its own cell and small panel (the CN3801
   charger is a separate PCB, future work).

What changed from the brainstorm: it recommended WiFi on a host's roof first. This module is
the **ridge eye with LTE instead of LoRa**: no WiFi, no mesh, no store on microSD. Pictures go
straight to `POST /stations/{slug}/frames`, which is already live (brainstorm §1).

---

## 1. Block diagram

```
 VIN 2.8–3.65 V (LiFePO4)  ── from Board A (GX12) or from the module's own cell
   │
   ├─ F1 PTC 1.1 A ── D1 SMAJ5.0A ── C bulk 220 µF
   │
   ├─ U1 RT9080-33 LDO (2 µA Iq) ──── 3V3 ── ESP32-S3-WROOM-1-N16R8 (always on, deep sleep)
   │                                   │
   │                                   └─ Q1 AO3401A (CAM_PWR) ── 3V3_CAM ─┬─ U2 XC6206-2.8 → AVDD
   │                                                                     ├─ U3 XC6206-1.5 → DVDD
   │                                                                     └─ DOVDD (3.3 V)
   │                                                                        OV5640 on 24-pin FPC
   │
   └─ Q2 AO3401A (LTE_PWR) ── U4 MT3608 boost → 3.9 V ── 470 µF + 22 µF ── EG800AK Pico
                                                         UART via BSS138 shifters (coordinator §2a)
```

Every peripheral rail is off between photos. The only things powered in sleep are the
ESP32-S3 (RTC timer), the LDO's quiescent current, and a VIN divider.

## 2. Parts

| Ref | Part | Why this one | India source |
|---|---|---|---|
| MCU | **ESP32-S3-WROOM-1-N16R8** | 8 MB PSRAM holds a full-size JPEG; 16 MB flash holds the upload queue (§5). Native USB for flashing, so no USB-UART chip drawing current. Castellated, hand-solderable | Robu, Evelta |
| Camera | **OV5640, 24-pin FPC, fixed focus, IR-cut, ~100–120° lens** | 5 MP, JPEG made in the sensor, and full manual control of exposure, gain and white balance through registers (§4). Fixed focus at infinity: the autofocus version needs a firmware blob and adds nothing for a horizon. IR-cut keeps colours honest for the cloud metrics | Robu, Evelta (check FOV and FF/IR-cut in the listing) |
| LTE | **7Semi EG800AK-CN Pico, CM-10150** | Same module and circuit as the coordinator (coordinator-board.md §2a). Cat 1 bis, bands cover Jio, Airtel and Vi. Supply 3.4–4.2 V; no antenna in the box | Evelta (₹867), Hubtronics (₹859) |
| U1 | RT9080-33GJ5 | 2 µA quiescent, 600 mA, ~40 mV dropout at 100 mA, so the MCU runs off a LiFePO4 cell down to ~3.1 V | LCSC **[verify India stock; fallback ME6211, costs ~1 mAh/day more]** |
| U2, U3 | XC6206P282MR, XC6206P152MR | Camera analog and core rails, only powered with the camera | common (coordinator uses XC6206) |
| U4 | MT3608 + 22 µH + SS34 | Boosts the LiFePO4 cell to 3.9 V for the LTE module (it needs 3.4–4.3 V). SOT-23-6, hand-solderable, already used on the coordinator | common |
| Q1, Q2 | AO3401A + 2N7002 drivers | High-side rail switches, 100 k pull-downs on the driving GPIOs so everything is off at boot. Q2 sits **before** the boost: a disabled boost still passes VIN minus a diode drop, which would leave the modem half-powered at ~3.0 V | common |
| Q3, Q4, U5 | BSS138 ×2, XC6206-1.8 | LTE UART level shifters, copied from the coordinator, with the same 1.8 V / 3.3 V 0 Ω choice. Evelta now says the Pico's UART is 3.3 V-ready; if the bench confirms that, these become DNP | common |
| J1 | GX12-4 panel socket | Power in: 1 VIN, 2 GND, 3–4 spare. Same family as the station's other ports | common |
| J2 | FPC 24-pin 0.5 mm, bottom contact | Camera | common |
| J3 | JST-SH-4 (Qwiic), **unpopulated** | I2C for anything later. See §4c | — |
| J4 | USB-C (data only for flashing, plus VBUS for bench power through a diode) | Native USB on GPIO19/20 | common |

## 2a. Which camera: what's available against what we need

**What the eye needs from a sensor**, in order: JPEG made in the sensor (the ESP32-S3 has no
fast encoder, and the sensor's own JPEG means no software encode term in §6); manual
exposure, gain and white balance; enough dynamic range for bright cloud over a dark ridge;
a ~100–120° lens; fixed focus. Resolution matters least: the dashboard shows 640×360 and the
upload is 1920×1080.

**What runs on an ESP32-S3** (Espressif's `esp32-camera` and `esp_cam_sensor` tables):

| Sensor | Res, optical size, pixel | JPEG in sensor | Verdict |
|---|---|---|---|
| OV2640 | 2 MP, 1/4", 2.2 µm | yes | The cheap default on every ESP32-CAM (₹200–700). Low dynamic range and noisy colour. Fine for the bench, not for the sky |
| OV3660 | 3 MP, 1/5", 1.75 µm | yes | Marked discontinued by Espressif. Smaller sensor than the OV5640. Skip |
| **OV5640** | **5 MP, 1/4", 1.4 µm, back-side illuminated** | **yes** | **The pick.** Best DVP sensor the S3 supports, with an on-chip image processor and full register control of exposure, gain and white balance. Reviews of the 160° modules complain they overheat when streaming continuously; the eye powers it for ~2 s per photo, so that doesn't apply |
| GC2145, GC0308, SC030, … | ≤ 2 MP | no | No JPEG: the S3 would have to encode in software. Skip |
| Arducam Mega 5 MP (SPI) | 5 MP | yes | Already rejected on cost (~₹5,250) and lead time in the brainstorm |

**The step up, if the OV5640's pictures disappoint: ESP32-P4 + a MIPI sensor.** The P4 has a
MIPI-CSI port, an image processor and a hardware JPEG encoder, and it needs no WiFi here (LTE
does the uplink). Espressif supports SC2336 (2 MP, 1/3", much bigger pixels than the OV5640,
so less noise and more range), and a third-party driver runs the Raspberry Pi Camera v2 (IMX219),
whose lenses and wide variants are everywhere in India. The costs: a raw-Bayer sensor means
tuning the P4's image processor (white balance, colour matrix, gamma) instead of using the
sensor's own, a newer chip whose deep-sleep current we haven't checked, and a new board
family. **Not for rev 0.** Look again after the OV5640 has run a fortnight.

**The OV5640 module to buy.** The listing must say four things, and most don't:

| | Want | Why |
|---|---|---|
| Connector | 24-pin, 0.5 mm FPC, "for ESP32-CAM" | Matches the board's connector and pinout |
| Lens | ~100–120° (65°, 100°, 120°, 130°, 160° all exist) | 120° keeps the ridge and plenty of sky without the strong fisheye of 160° |
| Focus | Fixed focus | Autofocus modules hang the lens on a voice coil. With no current it rests at infinity, which would do, but a loose lens on a windy mast is one more thing to shake out of focus |
| Filter | 650 nm IR-cut | §2b |

Indian stock is thin. Robu's OV5640 FPC module lists a 650 nm IR-cut and F2.0 but no FOV;
IndiaMART has the autofocus 78 mm version at ₹700; Fabtolab carries Adafruit's OV5640
breakouts (120° and 160°), which are a different board, not a 24-pin FPC. The wide, fixed-focus,
IR-cut 24-pin modules are mostly AliExpress / Tindie listings. For the bench, take whatever
OV5640 is in stock. For the mast, order the 120° FF IR-cut one from abroad if no Indian seller
has it.

## 2b. Is an IR-cut filter useful?

**Yes. Keep the standard 650 nm IR-cut filter.** Silicon sees out to ~1000 nm, and the IR-cut
filter stops everything past ~650 nm. What near-infrared would do for a sky camera:

- **The tempting part.** Clear sky is blue because air scatters short wavelengths far more than
  long ones (Rayleigh scattering goes as 1/λ⁴). In near-infrared clear sky goes dark while
  clouds, which scatter all wavelengths alike, stay white. Haze also scatters less, so distant
  ridges show up better. This is real: it's why infrared landscape photos have black skies and
  bright clouds, and why some research sky imagers add an ~800 nm band.
- **Why it doesn't work with these modules.** That effect needs a sensor that sees *only*
  infrared (an IR-pass filter, a monochrome picture). A "NoIR" colour module sees visible
  *plus* infrared, and the Bayer colour filters let infrared through roughly equally on red,
  green and blue. So every pixel gets a grey infrared wash on top of its colour: skies turn
  pale and pinkish, white balance drifts with the light, and the **red/blue ratio the cloud
  metrics depend on gets squashed toward 1**, making cloud and clear sky *harder* to tell
  apart, not easier. The dashboard photos would also stop looking like the valley people see.
- **At night it doesn't help either.** NoIR cameras are "night vision" only with an infrared
  lamp, and a lamp lights a few metres, not the sky. (It *could* light a snow stake a few
  metres away. That's the one niche, and not worth a second camera in rev 0.)
- **Switchable IR-cut** (the little motorised filter in CCTV cameras) gives both modes, at the
  cost of a solenoid pulse and a moving part in the cold and damp. No.

So: buy modules that state a 650 nm IR-cut filter. Several wide-angle "for ESP32" listings
are sold as night-vision NoIR without saying so clearly. If a listing doesn't mention the
filter, a quick test settles it: point the module at a TV remote and press a button. A NoIR
module shows the remote's LED flashing brightly; an IR-cut module barely shows it.

## 2c. One composite board, or separate modules on our own carrier?

Composite ESP32-S3 + camera + LTE boards do exist:

| Board | What's on it | ₹ / $ | Catch for us |
|---|---|---|---|
| [Waveshare ESP32-S3-A7670E-4G](https://www.waveshare.com/wiki/ESP32-S3-A7670E-4G) (and a SIM7670G version) | ESP32-S3, A7670E Cat-1 modem with GNSS, 24-pin camera connector (OV5640 or OV2640 depending on the SKU), 18650 holder, solar charging, microSD | ~$42–49 | Li-ion charger and holder, not LiFePO4. A7670E has FDD bands only (B1/3/5/7/8/20/28): it works on India's B3/B5/B8 but not B40 |
| [LilyGO T-SIMCAM](https://hubtronics.in/lilygo-t-simcam-with-ov5640-ir-cut-h654?tag=Sim) | ESP32-S3, camera (OV2640, OV5640, or **OV5640 with IR-cut**, all at Hubtronics), mPCIe slot for a LilyGO modem card bought separately | ₹2,149 for the OV2640 version, + modem card | Modem is a second purchase; 5 V USB or LiPo input |

Against our requirements:

| | Composite board | Separate modules on our carrier (§1) |
|---|---|---|
| Sleep current (req. 5) | **Unknown and probably poor.** Not published for either board; boards like these keep regulators, a battery charger, USB parts and LEDs powered, typically hundreds of µA or more. The modem's own sleep isn't gated | ~15 µA target, because every rail is ours to switch off |
| Power from Board A's LiFePO4 (req. 6) | Built around a 3.7 V Li-ion cell. The modems need ≥ 3.4 V, which a LiFePO4 cell only just gives, and Board A would be feeding a second charger | Designed for LiFePO4: the boost carries the modem through the whole cell range |
| Modem (req. 2) | A7670E / SIM7670G, not the EG800AK. Works, but a second modem family to learn next to the coordinator | Same EG800AK and circuit as the coordinator |
| 2020 enclosure (req. 1) | Box built around someone else's outline, holes and 18650 holder | Box built around our own outline |
| Repairs, supply | One vendor; if the board changes, the design changes | Each module replaceable on its own, all buyable in India |
| Time to first picture | **Days.** Nothing to design | A PCB to draw, order and debug |

**Verdict: separate modules for the eye itself.** The composite boards lose on exactly the two
requirements that make this module different from a hobby camera: barely any sleep current and
running off Board A's cell. The bench in §8a already uses separate parts (a camera board plus
the EG800AK Pico, joined by five wires), which tests the real modem and the real pin map, and
costs less.

A composite board earns a place only as a quick rig to collect photos from a window before the
carrier exists. If that's wanted, the T-SIMCAM with the IR-cut OV5640 is also the easiest way to
get an IR-cut OV5640 in India.

## 3. ESP32-S3 pin map

Camera pins copy the Freenove ESP32-S3-WROOM CAM / ESP32-S3-EYE map, so the stock
`esp32-camera` board definition works on the bench board and on this one unchanged.

| Signal | GPIO | Note |
|---|---|---|
| CAM XCLK, SIOD, SIOC | 15, 4, 5 | |
| CAM D7..D0 (Y9..Y2) | 16, 17, 18, 12, 10, 8, 9, 11 | |
| CAM VSYNC, HREF, PCLK | 6, 7, 13 | |
| `CAM_PWR` | 21 | high = camera rails on |
| LTE TXD → module RX, RXD ← module TX | 39, 40 | UART1, through the shifters |
| `LTE_KEY` (PWRKEY) | 41 | 2N7002 open-drain, as on the coordinator |
| `LTE_PWR` | 42 | high = boost and module on |
| `VIN_SENSE` | 1 (ADC1_CH0) | 2.2 M / 2.2 M divider + 100 nF, ~0.75 µA |
| Status LED | 2 | off in normal running |
| I2C on J3 | 47, 48 | unpopulated header |
| USB D−/D+ | 19, 20 | flashing and bench console |
| UART0 TX/RX | 43, 44 | 3-pin debug header |

Avoided: 26–32 (flash), 33–37 (octal PSRAM), strapping pins 0, 3, 45, 46.

**Back-powering (the lokki lesson):** with `3V3_CAM` off, the ESP32 must not drive the DVP
and SCCB pins high, or it powers the camera through its ESD diodes and the sleep current
climbs into the milliamps. Firmware deinitialises the camera, sets those pins to inputs with
no pull, and isolates them (`rtc_gpio_isolate`) before deep sleep. Same for the LTE UART
lines when the modem is off.

## 4. Exposure, and whether a light meter is needed

### 4a. Verdict: no separate light meter in rev 0

The camera is the better meter. It sees exactly the frame, through the same window and
filter, with the same spectral response. A separate lux sensor (VEML7700 or BH1750) would
see a different field through a different window, so its reading would have to be calibrated
against the camera anyway before it could set the camera's exposure. For the two things a
meter would do here, there are free alternatives:

| Job | Light meter | What rev 0 does instead |
|---|---|---|
| Set the exposure | lux → exposure table, calibrated per lens | Meter with the sensor itself (§4b) |
| Day or night schedule | lux threshold | Sun elevation from the clock and the station's lat/lon, plus "the sensor ran out of exposure" (§4b) |
| Record how bright it was | a lux reading | Exposure time × gain from §4b, saved with every photo |

The one thing a lux sensor would add is a brightness reading **while the camera is off**,
every minute for microamps. That is a sky-brightness instrument, and it belongs on Board B
next to the MLX90614 if anyone wants it. J3 is there, unpopulated, so it costs nothing to add
later (VEML7700 would be the pick: it reads up to ~120 klx, where the BH1750 saturates at
~65 klx in sun).

### 4b. How a photo is taken

1. Power the camera, initialise at a small frame size (e.g. 320×240) with the OV5640's own
   auto exposure and auto gain on.
2. Let it settle for ~10–15 frames (~0.5–1 s), then read back the exposure (registers
   0x3500–0x3502) and gain (0x350A–0x350B). That product is the light reading.
3. Apply the project's rules and switch to manual (0x3503 = 0x03):
   - bias about −0.3 to −0.7 EV, because auto exposure on a scene with a dark ridge in it
     blows out the cloud tops, and the clouds are the subject;
   - cap the gain (start at 2×) and lengthen the exposure instead, to keep noise down;
   - fixed daylight white balance gains (0x3406 = 1, 0x3400–0x3405), so colours and the
     red/blue cloud ratio are comparable from frame to frame. Calibrate once on a clear day.
4. Switch to the full frame size (1920×1080 by default), throw away one frame, capture the
   JPEG.
5. Store exposure, gain and the derived EV with the frame (a JPEG comment segment, so the
   server needs no change).

If auto exposure hits its ceiling (maximum exposure at the gain cap) and the frame is still
dark, it is night or very dark weather: the scheduler drops to the night cadence. Metering
this way costs ~0.03 mAh per photo, a few percent of the budget.

Night exposures: the OV5640 can stretch exposure to around a second by lengthening the frame
timing. Rev 0 doesn't try. Night frames are for "is it snowing / is there moonlight", not
astrophotography; the MLX90614 is the night cloud instrument.

## 5. Firmware outline

ESP-IDF in C (not MicroPython like the coordinator): `esp32-camera` and PSRAM frame buffers
are first-class there, and so is `esp_modem` for PPP over the EG800AK.

```
wake (RTC timer)
  read VIN at rest → pick cadence tier (§6c)
  is a photo due? → capture (§4b) → append JPEG + capture time to the flash queue
  is an upload due (or the queue is getting full)?
      LTE_PWR on, PWRKEY pulse, PPP up (esp_modem)
      for each queued frame: POST /stations/{slug}/frames?ts=<capture time>
                             Authorization: Bearer <station key>; drop it on 2xx
      take the time from the HTTP Date header (keeps the RTC honest)
      LTE off
  compute next wake, isolate pins, deep sleep
```

- **Batch uploads.** Registering on the network costs more than sending a photo, so photos
  are taken on one schedule and uploaded on a slower one. The server already accepts late
  frames with `?ts=`.
- **Queue in flash, not microSD.** A LittleFS partition of ~12 MB holds ~60 full-HD frames,
  about a day of daytime photos if the network is down. Oldest are dropped first. No SD card
  means no SD rail and no card to fail on a mast.
- **Clock:** the ESP32-S3's internal RTC drifts about a percent, a few seconds per sleep. It is
  corrected on every upload, which is good enough for a capture timestamp.
- **Config** (station slug, key, lat/lon, cadences, APN) in NVS, set over USB at install.
- **A camera is a station:** register it with `sensors: 0`. No cloud change needed. Before
  the first one goes up, fix the 14-day frame retention (brainstorm §1a).

## 6. Power

All cell-referred at VIN ≈ 3.2 V (LiFePO4). **Datasheet arithmetic, not measured.**

### 6a. Per event

| Event | Estimate | mAh |
|---|---|---|
| Photo: S3 + camera, ~2 s at ~200 mA | | ≈ 0.11 |
| Upload session: modem on, register, PPP, ~15 s at ~0.2 A cell-side | | ≈ 0.9 |
| …plus sending 3 frames × ~200 kB, ~5 s at ~0.55 A cell-side | | ≈ 0.8 |
| Sleep: S3 ~8 µA + LDO 2 µA + divider 0.75 µA + leakage | ~15 µA **[measure]** | 0.36 / day |

### 6b. Default schedule and daily total

| | Photos | Uploads | mAh/day |
|---|---|---|---|
| Day (sun above −3°): one photo / 10 min, upload every 30 min | 72 | 24 | ≈ 50 |
| Night: one photo / hour, upload every 3 h | 12 | 4 | ≈ 8 |
| Sleep | | | ≈ 0.4 |
| **Total** | **84** | **28** | **≈ 58 mAh ≈ 0.19 Wh** |

Uploading hourly instead of every 30 min brings the total to about 46 mAh/day at the cost of
fresher pictures. The modem dominates; the camera and sleep are small.

Data: 84 × ~200 kB ≈ 17 MB/day ≈ **500 MB/month** at 1920×1080. At 1280×720 about half.
The SIM caveat from the brainstorm stands: consumer prepaid packs play validity games; get an
M2M quote.

### 6c. Two ways to power it

**Standalone.** One LiFePO4 32700 (6 Ah, the cell Board A uses) gives **~100 days with no
sun**. Panel: 0.19 Wh/day ÷ (0.5 peak-sun-hours in monsoon × 0.6) ≈ 0.6 W, so a **1–2 W,
6 V-class panel** (not 5 V: CN3801 UVLO). The charger and the cell's protection strip go on
the separate CN3801 PCB (future work); until then a bench supply or a charged cell runs it.

**From Board A.** A two-core cable from Board A's cell (the protected P+ side) to J1. Board A
rev 0 has no spare power connector: the SKY port's GX12-4 carries VBAT and GND, so the
simplest tap is a second GX12 on the core box wired to the same VBAT/GND, or a Y at the SKY
cable. Things to be careful about:

- **Energy.** Board A's panel is ~1 W (100 × 70 mm). In monsoon that is ~90 mAh/day, and the
  leaf already uses a good share of it (todo #9). Adding ~58 mAh/day leaves no margin. Either
  fit a 2 W panel on Board A, or run the camera on its economy schedule.
- **The leaf comes first.** The camera reads VIN at rest and steps down well before the leaf
  would notice: full schedule above 3.25 V, hourly uploads 3.15–3.25 V, night schedule all day
  3.05–3.15 V, stop below 3.05 V. The leaf skips the PMS7003 at 2.90 V and hibernates at
  2.80 V (`firmware/leaf/src/config.h`), so the camera is always the first to give up.
  (LiFePO4's flat curve makes these tiers coarse; they guard the bottom, not the middle.)
- **Brownout.** LTE bursts pull up to ~1.5 A through the cable. The boost on this board rides
  through the cable's voltage drop, and the cell itself sags only ~0.1 V, so the leaf's MCU
  should not see it. Use 22 AWG or thicker, and test it: the leaf's 2-flash reset loop is the
  sign if this is wrong.

## 7. Enclosure and mount

Printed in ASA like the rest of the station kit, and built as a script in
`hardware/enclosures/station/` (new `eye.py`) so it shares `params.py`: the 2020 T-nut
holes, the TPU gasket groove, GX12 flange cut-outs.

- **Box:** about 85 × 65 × 45 mm inside, body + lid with the station's TPU gasket. Board on
  the back wall, the EG800AK beside the ESP32, an FPC LTE antenna stuck to the inside of a side
  wall (the printed wall is transparent to RF; an SMA bulkhead is the fallback if signal is
  weak at a site).
- **Window:** 2 mm glass, ~30 × 30 mm, bonded with neutral-cure silicone into a pocket on the
  front face. The front face is tilted forward ~15° so drops run off and the glass doesn't see
  the sky directly above it, with a short visor over it against rain and high sun. Black foam
  ring between lens and glass to stop reflections.
- **Camera aim:** the camera holder inside sets the pitch (a param; reprint to change). The
  ridge should sit in the bottom third of the frame (brainstorm §6a). Pan is set by where on
  the mast or crossarm it is bolted.
- **Mount:** two tabs on the back, **M5 button head + 2020 T-nut**, the same hardware as every
  other part on the mast.
- **Ports:** J1 GX12-4 (power), a Gore-type vent, desiccant inside. USB-C stays inside the box
  for flashing.
- **Heater:** none in rev 0. If fogging turns out to be a problem, a resistor heater on the
  window needs ~1.5 W and dominates the whole budget (brainstorm §6b). Decide after a winter.

## 8. Build order

1. **Bench proof with bought boards, no PCB** (parts in §8a). Goal: a manually exposed
   photo arrives on the dashboard over LTE. This retires the firmware risk (§4b and §5)
   before anything is drawn.
2. **Sleep current on the bench board** is meaningless (USB-UART chip, LEDs), so measure
   only the per-event charge with a USB power meter or a shunt.
3. **Draw the carrier** in EasyEDA from §1–3, reusing the coordinator's LTE page.
4. **Print the enclosure** (`eye.py`), first with a glass offcut and the bench boards inside,
   pointed out of a window for two weeks (brainstorm §10 step 2).
5. Order the carrier, measure sleep current (target ≤ 20 µA), then put one on a mast.

### 8a. Bench parts: the shopping list (checked 2026-12-01)

Prices include GST, stock as each page showed it on 2026-12-01. Ordering is Anish's.

| # | Buy | Where | ₹ | Stock | Note |
|---|---|---|---|---|---|
| 1 | ESP32-S3 WROOM N16R8 dual USB-C board + OV5640 kit (**68°, fixed focus**, maker part ty-ov5640-v2.0) | [Amazon.in B0HLP1Z85K](https://www.amazon.in/dp/B0HLP1Z85K) | 1,499 | in stock | The chosen bench board and camera in one order, 10-day return. The lens is given only in the listing's details table. The "MIPI" in the listing is wrong: it's the 24-pin parallel camera. IR-cut isn't stated, so do the TV-remote test (§2b) within the return window. Check the camera pin map against §3 when it arrives. Fallback: [Robosap S3 board](https://robosap.in/product/esp32-s3-n16r8-development-board-with-ov2640-camera/) ₹1,145 + [OV5640 B0HCYQJ8L3](https://www.amazon.in/OV5640-Camera-Module-HFOV-24-pin/dp/B0HCYQJ8L3) ₹699 |
| 3 | 7Semi EG800AK-CN Pico, **CM-10150** | [Evelta](https://evelta.com/7semi-eg800ak-cn-4g-lte-pico-module/) | 867 | 275 | Evelta now lists the supply as 3.3–4.2 V and says the UART connects to a 3.3 V MCU with no level shifter. Not the CM-10153 GNSS variant |
| 4 | 4G LTE FPC antenna, 52 × 24 mm, 10 cm cable, u.FL, 700–2700 MHz | [Evelta](https://evelta.com/4g-lte-fpc-antenna-52x24mm-13cm) | 57 each | ~4,000 | Buy two: one for the bench, one for the first enclosure |
| 5 | Nano SIM with a data pack | Jio or Airtel shop | — | — | Note the APN |
| 6 | MT3608 boost module ×2 | [Robocraze](https://robocraze.com/products/mt3608-dc-dc-boost-module-2v-24v) | 35 each | — | Robu's listing was out of stock. Buyers rate these at ~1 A in practice, which is near what the modem may pull; this is exactly what the bench should find out (§9). Start with the modem straight off an 18650 Li-ion (3.6–4.2 V is in range), then switch to LiFePO4 + MT3608 |
| 7 | 470 µF 10 V low-ESR + 22 µF ceramic | drawer | — | — | Across the modem's supply pins |
| 8 | INA219 module (CJMCU-219) | [Probots](https://probots.co.in/ina219-power-monitoring-sensor-dc-power-supply-sensor-breakthrough-module.html) | 289 | in stock | In the modem's supply lead, logged by the ESP32 during uploads |
| — | Level shifter, 1.8 V regulator | — | — | — | Probably not needed now (see item 3). Still check the modem's TX idle level with a meter before connecting |
| — | 18650 Li-ion, LiFePO4 32700 + holders, multimeter, USB-C cable | in stock | — | — | |

**≈ ₹2,850** for items 1, 3, 4, 6 and 8, plus the SIM.

**For the mast, later: the 120° fixed-focus IR-cut OV5640.** No Indian seller lists it. The
wide-angle OV5640 lens-option listings on AliExpress (e.g.
[1005003006706291](https://www.aliexpress.com/item/1005003006706291.html), offering 66°–222°)
are where it is. I couldn't open AliExpress pages to read the variants, so choose them on the page:
**120°, FF (not AF), 650 nm (not 850 nm / night vision), 24-pin, 75 mm FPC.** Order it now
so it's there after the bench test. The bench's 68° module answers everything else in the
meantime.

Not needed for the bench: a light meter (§4a), a microSD card, an LDO or switches (those are
PCB work), or the enclosure.

## 9. Open items

- **[verify]** EG800AK-CN peak current. Cat 1 bis has no 2G bursts, so it should be well
  under the 2 A the coordinator sheet allows for, but the MT3608 and the Board A cable are
  sized on ~1.5 A. Measure in step 1.
- **[verify]** The OV5640 module's FPC pinout and which rails it expects from the host (some
  modules carry their own regulators and want only 3.3 V). Pick the module, then finalise
  U2/U3.
- **[verify]** EG800AK UART level (same open question as the coordinator); fit the matching
  0 Ω link.
- **[verify]** RT9080 availability in India; ME6211 is the fallback.
- **[decide]** Default resolution (1920×1080 vs 1280×720) once the data plan is known.
- **[decide]** Upload every 30 min or hourly by day (§6b).
- **[cloud]** Frame retention (brainstorm §1a) before the first camera goes up.
