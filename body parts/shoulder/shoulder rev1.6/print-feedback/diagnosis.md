# Rev 1.6 PLA print: why it needed a hammer and why the gears locked (2026-12-19)

Inputs: the build report and answers of 2026-12-19, the generator `../cad/gen_actuator_3mf.py`, and the new check
`body parts/cad-tools/cli/gear_check.py` run on `gear_fit_spec.json` (output: `gear_check.txt`). Nothing in rev 1.6 was changed.

## 1. What the build showed

- **Print:** all parts in PLA on a Bambu P2S, 0.4 mm nozzle, straight from `actuator_print.zip`. That zip is byte-identical to the Downloads copy (MD5 96e8805a…), so the printed geometry is the model. The fit coupon was not printed. The cartridge and the housing bore were sanded.
- **Needed a hammer:**
  - planet pins into the carriers, and the carrier halves onto the pins;
  - ring-2 or its Ø3 dowels;
  - the cartridge into the housing, with its Ø4 dowels;
  - the rear plate plug into the housing.
- **Pushed in by hand:**
  - the 61813 bearings onto the Ø65 hubs and into the Ø85 cartridge;
  - the HK0810 cups into the Ø12 planet bores;
  - ring-1 into the housing.
- **Gears:** each planet spun freely on its pin alone. Both stages were tight, and the same all the way round.
- **The first prototype ran free from the start.** It had PETG-CF gears and a PLA housing, on another printer.

## 2. Root cause of the hammering (design, confirmed against the build)

The print files were drawn with metal or PETG fits, never with PLA fits. Every joint that needed a hammer belongs to one of two groups:

| Group | Joints | Drawn clearance | Why it jams |
|---|---|---|---|
| Steel pin in a small printed hole | <ul><li>planet pins Ø8 (R7 and H7 holes)</li><li>ring-2 dowels Ø3</li><li>cartridge dowels Ø4</li></ul> | 0 (hole = pin; ISO 8734 dowels are m6, so they are larger than the hole) | Small FDM holes print undersize: 0.1 mm is normal (Slic3r manual), 0.2–0.3 mm is measured (Prusa forum), and 0.26 mm was needed (Processes 2023, doi 10.3390/pr11102810); the links are in `body parts/elbow/elbow v0/fit-failure.md`. On Ø3–Ø8 this is 2–8 % of the diameter, which is a hammer fit. The carrier front halves also meet the pins with their bed face, which has the elephant-foot lip. |
| PLA into PLA with a sharp bed-face edge in front | <ul><li>cartridge Ø89 spigot (0 clearance)</li><li>plate plug (0.30 per side)</li><li>ring-2 (0.30 per side)</li></ul> | 0 to 0.30 per side | <ul><li>The project's own gate for a PLA slide is **0.45 per side** (`agent-guide/humanoid-cad-gates.md`). The 0.30 is the PETG value.</li><li>Each of these parts enters bed face first, so the elephant-foot flare is the leading edge. For the spigot, the housing entry was on the bed as well.</li><li>None of the edges has a lead-in chamfer.</li></ul> |

The same mistake was found in the elbow v0 build (`fit-failure.md`) before rev 1.6 was drawn. Rev 1.6 did not carry that lesson over and relied on the fit coupon. That was a design error.

**What the model does not explain yet.** With one uniform hole error (0.1–0.2 mm), the check predicts that the bearings, the needle cups and ring-1 needed a press. The build says hand. So on this printer the large holes and bosses (Ø12–Ø85) came out close to size, while the small holes came out well under. The deviation depends on size, and one number per process is wrong. The fit coupon (51.1–51.3) measures exactly this. Until it is printed, the FDM numbers in `gear_check.py` stay assumptions.

## 3. Root cause of the gear tightness (design; there is no margin)

- **The drawn backlash is 0.05 mm per mesh.** `BACKLASH_HALF = 0.025` per gear is the same in rev 1.4, 1.5 and 1.6.
- **It is gone when each printed flank grows by 0.0235 mm** (`gear_check.txt`: flank growth that locks = 0.0235, both stages). A 0.01 mm loss of centre distance costs another 0.0073 mm (2 tan 20°, smoke test).
- **Typical FDM error is two to four times that 0.0235.** A gear set drawn like this runs or locks depending on a few hundredths of extrusion width. That explains why the PETG-CF gears on the first printer ran and the PLA gears on the P2S did not, without needing anything else to differ. The material and printer change was the trigger. The missing margin is the cause.
- **Ruled out:**
  - crushed needle cups: each planet spun freely on its pin alone;
  - sun-1 or ring-2 off-centre: that would give a tight spot once per turn, and the tightness was uniform.
- **Also predicted, not measured:** ring-1 pressed into a tight bore pushes its teeth in by about 0.04–0.08 mm (Lamé, PLA). That adds to stage 1 only.

## 4. Still open

1. **The third planet "hit the neighbour's teeth" on the bench.** In the model, neighbouring planets are 7.08 mm apart (stage 1) and 9.99 mm (stage 2). Print error cannot close that. The test print, or a photo at the next teardown, settles it.
2. **Rotor holes.** The motor has M3 on about Ø30.5. The user asked for rev 1.4's M3 on Ø31. In a Ø3.4 hole an M3 has 0.2 mm of play. A Ø31 pattern puts each hole 0.25 mm off a Ø30.5 circle. That is fine to re-drill on a print, but it matters for the hardened steel sun-1. A caliper reading is needed before the steel drawing.

## 5. Assembly steps, scored on what the collision check ignored

| Step (`assembly.md`) | At once | Blind | Fit as drawn (PLA) | Score |
|---|---|---|---|---|
| 26: cartridge onto the housing | <ul><li>sun-2 into 3 planet-2 meshes</li><li>Ø89 spigot</li><li>2 × Ø4 dowels</li><li>ring-2 dowels pass</li><li>wave spring</li></ul> | yes | hammer | worst |
| 16: carrier-2 front half | 3 pins in H7 holes + bearing OD into Ø85 | partly | hammer | high |
| 9: carrier-1 front half | 3 pins | no | hammer | high |
| 8 / 11: pins pressed into the rear halves | 1 per pin; squareness comes from 3 mm of hole in carrier-1 | no | hammer | high |
| 23: carrier-1 into the housing | 6 meshes (3 planets × sun and ring) | no | gears lock | high |
| 19: ring-1 and 2 dowels into slots 43 mm down | 3 | yes | hand | medium |
| 14: ring-2 dowels | 2 radial | no | hammer | medium |
| 21: motor sub-assembly | plug + 2 grooves | partly | plug lip | medium |

## 6. The new check

`body parts/cad-tools/cli/gear_check.py` with `cadkit/gearcheck.py` covers:
- backlash and tip clearance per mesh as made;
- the ring squeezed by its press fit;
- the flank growth that locks a mesh;
- caliper numbers (Wk / Mi);
- each joint's clearance, entry lip and push force, next to what the build reported.

It covers FDM ideal, good, typical and poor, and steel on the ISO bands from the milling drawings. Smoke tests: 4 known answers, all pass.

**Steel result:** no mesh locks, and every fit matches the drawing's intent. Ring-1's K6 fit moves its teeth in by 0.002 mm.

**Not in the steel case yet:**
- gear run-out (ISO 1328 grade 8);
- pin-hole position (Ø0.02);
- ring coaxiality (Ø0.03);
- heat-treatment distortion of the unground internal teeth.

These are the next addition, before the steel drawings change.
