# Shoulder Rev 1.7: first metal build

Rev 1.7 is Rev 1.6 made ready to mill. The decisions below were taken with the user on 2026-12-19, after the Rev 1.6 PLA print review (`../shoulder rev1.6/print-feedback/diagnosis.md`).

- **Model:** `cad/gen_actuator_3mf.py`. Its checks are in `cad/checks.txt`.
- **Drawings:** `cad/gen_milling_pack.py`. Its checks are in `cad/milling/drawing_checks.txt`.
- **Gear and fit check:** `checks/gear_check_steel.txt`, made by `body parts/cad-tools/cli/gear_check.py`.

Rev 1.6 is unchanged and stays as the record of what was printed.

## 1. Material: EN8 / C45, no heat treatment

| | Rev 1.6 | Rev 1.7 |
|---|---|---|
| Gears (sun-1, planets, rings, sun-2) | 20MnCr5 carburized, 58–62 HRC | **C45 / EN8 normalized, no heat treatment** |
| Carriers, cartridge | 20MnCr5 annealed | C45 / EN8 |
| Continuous output | about 30–37 N·m | **about 5 N·m** (contact stress governs) |

**Why:** the user wants a cheap first metal build to prove fits and motion.

The torque limit is scaled from the Rev 1.6 stage-2 continuous load: σH 1350 MPa and Lewis 243 MPa at about 30 N·m (`../shoulder rev1.6/cad/calc.txt` §3). The allowables come from `cadkit/materials.py`. C45 carries about (550/1350)² × 30 ≈ 5 N·m in contact and 180/243 × 30 ≈ 22 N·m in bending.

**Do not load this build past about 5 N·m continuous, or about 8 N·m for short peaks.** Hardened gears come later. The drawings then need only a material and heat-treatment change.

**What the material changes:**
- There is no heat-treatment distortion, so the internal teeth are wire-EDM'd to size and stay there.
- Soft teeth wear, so backlash grows in service.
- Thermal expansion is the same as before, since everything in the gear train is still steel.

## 2. Backlash 0.08 mm per mesh (was 0.05)

`BACKLASH_HALF = 0.04` per gear. Every mesh was checked against ISO 1328 grade 8 run-out, pin true position Ø0.02 and ring coaxiality Ø0.03 (`gearcheck.steel_backlash`):

| Per mesh | Worst-case minimum (planet-ring) | RSS minimum | Output play | At 300 mm arm |
|---|---|---|---|---|
| 0.05 (Rev 1.6) | +0.006; locks above 0.01 mm of distortion | +0.027 | 0.154° | 0.81 mm |
| **0.08 (Rev 1.7)** | **+0.036**; still +0.014 at 0.03 mm of distortion | **+0.057** | **0.246°** | **1.29 mm** |

- The root stress rises 2.0–2.5 % from the thinner teeth.
- Contact ratio does not change, because it depends on the tip and base circles.
- Rev 1.6 had a printed-gear problem too: its gears locked once each flank grew by 0.0235 mm. That threshold is now 0.0376 mm.

## 3. Cartridge spigot Ø89 → Ø88

The 8 housing M3 threads on PCD Ø93 had **0.5 mm** of wall to the Ø89 bore. Tapping could bulge the bore and jam the cartridge.

The wall is now **1.00 mm** (`checks.txt`: "housing M3 thread wall to the spigot bore"). The PCD could not move out, because the Ø5.8 counterbores in the cartridge flange would break its Ø100 edge.

The cartridge wall over the Ø85 bore is now 1.5 mm. The ring-2 dowel bearing on that wall is 471 N / (3 × 1.5) = 105 MPa, against Rp 430 MPa for C45. The ring-2 dowel now goes 3.6 mm into the ring and ends 0.1 mm inside the Ø88 spigot, so the housing bore still captures it.

## 4. Ring-1: radial dowels replace the axial ones

**What Rev 1.6 had:**
- Two axial Ø3 holes, 1.25 mm from the tooth roots.
- Two 3 mm housing slots at the bottom of a 41.5 mm deep bore.

**What Rev 1.7 has:**
- Two radial Ø3 × 8 dowels at 45° and 225°, through the housing wall and 3 mm into the ring rim.
- 2.53 mm of steel to the tooth roots.
- Each dowel sits 2.48 mm below the housing outside.

The vendor fits ring-1 into the warm housing, then drills and reams both parts together. That pair stays together. Secure the dowels with Loctite 638, because their outer end faces open air.

## 5. Sun-1

- **The teeth are cut by gear shaping or power skiving.** The Ø45 flange is 4.8 mm from the teeth. No hob larger than Ø9.6 clears it, and no m0.8 hob that small exists (`gearcheck.hob_reach`).
- **Sun-2** may be hobbed only with a hob of Ø22 or less, since the Ø60 plate is 11 mm away. Otherwise it is shaped.
- **Rotor screws: 4 × M3 × 6, ISO 10642, on Ø31.** This is the Rev 1.4 pattern, chosen by the user. The user reads the motor at about Ø30.5, and no datasheet gives the circle.
  - The vendor marks the hole centres only.
  - At fitting, the holes are spotted through from the rotor and drilled (mild steel allows this).
  - The Ø45 flange leaves room for any circle from Ø28 to Ø38.
- **Not yet done:** centring sun-1 on the Ø2.9 stub. It needs a micrometer reading of the stub.

## 6. Drawings

**Every sheet is now tested in four ways:**

1. Every dimension is found on the solid. This was already in Rev 1.6.
2. **Every face that touches another part** in the assembly STEP carries a tolerance, an ISO fit code or SELECTIVE. A tapped hole carries a thread class such as M3-6H. The touching faces are found by measuring the distance from each cylindrical face to every other solid (≤ 0.02 mm).
3. Every "NOTE n" on a sheet points at a note that exists.
4. **No text sits on a part edge or on section hatching.** Each rendered text box is tested against every edge polyline and section area.

**Also added to the sheets:**
- True position Ø0.05 on the countersunk holes that sit beside dowel pins:
  - carrier-1 front, to the pin holes, cut in the same setup;
  - cartridge M2.5 holes, to Ø88;
  - cover, to Ø80.
- Corner limits at every fitted seat: R0.2 at the ring and spigot seats, R0.6 at the 61813 shoulders.
- A runout Fr row and a backlash row in each gear table.
- The M5 arm screw thread limited to 7 mm.
- The statement "all tolerances are final-part values, no heat treatment".

**Each sheet is written as PDF, PNG and DXF** (R2010, mm, 1:1 A3 paper, layers PART / THIN / HIDDEN / CENTRE / HATCH / TEXT).

## 7. Rear plate stays PETG (user's choice)

The torque reaction goes through 8 radial M3 screws threaded about 5.7 mm into the PETG plug, on a radius of about 44 mm. The thread bearing stress per screw is F / (3 × 5.7):

| Output torque | Force per screw | Bearing stress in PETG |
|---|---|---|
| 5 N·m (this build) | 14 N | 0.8 MPa |
| 30 N·m (hardened build) | 85 N | 5.0 MPa |
| 50 N·m (proof) | 142 N | 8.3 MPa |

At 5 N·m creep is no concern. At 30 N·m continuous, 5 MPa is about 10 % of PETG yield, where long-term creep starts to matter. That estimate is from general plastics guidance, not a measured PETG creep curve. **Revisit the plate before the hardened build.** The arm's bending moment also passes through the plate, and it is not in this estimate.

## Still open

1. **Rotor hole circle** (Ø30.5 or Ø31) and the **stub diameter**: caliper and micrometer readings are needed before hardened sun-1 parts are made.
2. **Third planet hitting its neighbour** on the Rev 1.6 bench build. The model gap is 7.08 mm. This is not explained.
3. **Homing magnet in a steel flange.** C45 is magnetic, so test the DRV5033 trigger at 1.4 mm on a C45 scrap.
4. **Radial M3 countersinks on the curved Ø100 housing outside.** The heads do not seat flat. A spot face was not added, because it is not decided.
5. **Dowel stock lengths** (Ø3 × 5, Ø4 × 8): confirm with the supplier. The ISO 8734 length table could not be checked online.
6. **Assembly step 26** (cartridge onto the housing) is still a blind multi-alignment. See `assembly.md`.
7. **DWG:** only DXF is written. DWG needs a converter such as the ODA File Converter, which is not installed.
