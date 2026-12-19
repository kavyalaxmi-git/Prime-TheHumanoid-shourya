# Shoulder Rev 1.7: bought parts (first metal build)

These are the bought parts for one actuator. The gearbox parts are the same as Rev 1.4. Their full specification (materials, heat treatment, fits, inspection numbers) is in `body parts/shoulder/shoulder rev1.4/shoulder-bom.md` and `parts.md`. This file lists what to buy and marks the Rev 1.5, 1.6 and 1.7 changes. The machined parts (EN8 / C45 and 6082-T6) are in `cad/milling/` (drawings PDF + DXF, STEP); the rear plate stays a PETG print.

## Motor and electronics

| Qty | Part | Spec | Note |
|---|---|---|---|
| 1 | BLDC motor | EaglePower LA8308 KV90. Measured Ø92.0 × 27.5 flat to flat. Hex stands 6.7 | **Rev 1.5:** the glued Ø10 cover is removed |
| 1 | Encoder magnet | The Meukron kit magnet: diametric, Ø6 or Ø8 × 2.5 (not measured) | **Rev 1.5:** glued bare on the hex face, centred. No grease on it |
| 1 (+1) | Encoder board | Meukron AS5047P, 30 × 30, rhombus 24 / 19, M3 free holes | — |
| 1 (+2) | Homing hall sensor | TI DRV5033FAQDBZR, SOT-23 | 10 kΩ pull-up to 3.3 V |
| 1 (+2) | Homing magnet | Ø3 × 2 NdFeB N52, axial | In the output flange rim |
| 1 (+1) | Winding thermistor | 10 kΩ NTC | Thermal epoxy on the end winding |

## Bearings, spring, pins

| Qty | Part | Spec |
|---|---|---|
| 1 (+1) | Rear output bearing | 61813-2Z/C3, 65 × 85 × 10 |
| 1 (+1) | Front output bearing | 61813-2RS1/C3, 65 × 85 × 10 |
| 6 (+2) | Planet needle bearings | HK0810 drawn cup, 8 × 12 × 10 |
| 1 (+1) | Wave spring | Smalley SSB-0335 (alternate Lispring LB-0335) |
| 6 | Planet pins | 52100 Ø8 h6 ground shaft, 58–64 HRC. 3 × 17 mm, 3 × 23 mm, abrasive cut, **0.3 × 45° lead-in on the pressed end (Rev 1.7)**. **Rev 1.6:** no vent flat. R7 in the rear carrier half, H7 in the front |
| 2 (+2) | Ring-1 dowels | ISO 8734 Ø3 × 8, m6. **Rev 1.7:** radial, through the housing wall into ring-1, in holes the vendor reams with the ring fitted. Loctite 638 |
| 2 (+2) | Cartridge dowels | ISO 8734 Ø4 × 8 |
| 2 (+2) | **Ring-2 dowels** | **ISO 8734 Ø3 × 5, m6.** Radial, through the cartridge wall, 3.6 into ring-2 (Rev 1.7). Confirm the Ø3 × 5 and Ø4 × 8 lengths are stock with the supplier |
| 2 | Torso dowels | Ø4 × 10, slip into the plate's Ø4.0 holes (supplied with the torso) |
| 12 + 2 | Thrust washers | 0.3 mm hardened strip: Ø14/8.2 × 12 (DIN 988 8 × 14 × 0.3), **Ø55/47** × 1 (Rev 1.6, was Ø48/42), Ø40/24 × 1 |
| 1 set | Motor shims | 0.25 and 0.5 mm, Ø50 / Ø21.1, **8 × Ø4.5 on Ø40, 45° apart** (2026-12-02: 8 motor positions). Nominal pack 1.0 |

## Screws and inserts

| Qty (+spare) | Part | Standard | Joint | Torque |
|---|---|---|---|---|
| 4 (+4) | M2 × 4 countersunk | ISO 7046 / 14581 | Lid to plate (Ø1.7 pilot in PETG) | hand tight, about 0.2 N·m |
| 4 (+4) | **M3 × 5 button head** | **ISO 7380** | Board to plate bosses (Ø2.5 tapped). **Rev 1.5:** was M3 × 6 pan, which hit the lid | about 0.4 N·m in PETG |
| 8 (+4) | M3 × 8 countersunk | ISO 10642, 12.9 | Housing to plate plug, radial. Tap M3 in the Ø2.5 holes | 0.8 N·m in PETG; 1.2 N·m in a 6082 plate |
| 4 (+2) | **M4 × 12 countersunk** | **ISO 10642** | Stator to plate through the shims, 4.3–5.3 mm thread in the motor. **Rev 1.5:** was M4 × 16, which could not be fitted | ≤ 2.0 N·m, Loctite 243 |
| 6 (+4) | **M4 heat-set insert** | Brass, for a Ø5.6 hole, 8.1 long (for example Ruthex M4 × 8.1) | Torso screws into the printed plate. **Rev 1.5:** replaces the helicoil | — |
| 6 | M4 torso screws | ISO 4762, length set by the torso bracket | Torso to plate | 1.5 N·m into the inserts |
| 4 (+4) | **M3 × 6 countersunk** | **ISO 10642**, 12.9 | Sun-1 to rotor, 4 × M3 on about Ø31, 3 mm of thread. **Rev 1.7:** the motor has M3 (user's reading about Ø30.5); sun-1 holes are transfer-drilled at fitting | 1.0 N·m, Loctite 243 |
| 3 (+2) | M3 × 10 countersunk | ISO 10642, 12.9 | Carrier-1 front plate to posts | 1.2 N·m, Loctite 243 |
| 8 (+4) | M3 × 10 socket head | ISO 4762, 12.9 | Cartridge flange to housing | 1.2 N·m, Loctite 243 |
| 3 (+2) | M4 × 16 socket head | ISO 4762, 12.9 | Carrier-2 halves. **Rev 1.6:** the pins now carry the torque | 4.0 N·m, Loctite 243 |
| 8 (+4) | M2.5 × 6 countersunk | ISO 7046 / 14581 | Cover to cartridge | 0.8 N·m, Loctite 222 |
| 6 | M5 arm screws | ISO 4762, 10.9 or 12.9 | Arm to output flange. **At most 7 mm of thread in the flange** (the holes are M5 ↓7) | 8.0 N·m, Loctite 243 |

## Consumables

| Item | Use |
|---|---|
| PETG filament | Rear plate, 72 g solid (the only printed part of this build) |
| NLGI-2 EP grease, about 5 g | Gears, needles, thrust washers. None on the magnet or the board |
| Loctite 243, 222 and 638 | As above; 638 on the ring-1 dowels |
| Cyanoacrylate or epoxy | Magnet on the hex face |
| Structural epoxy, thermal epoxy | Homing magnet, thermistor |
