# Shoulder Rev 1.7: assembly (first metal build, EN8 / C45)

**This order is checked in the model.** `cad/gen_actuator_3mf.py` runs it as the `ASSEMBLY` table, 41 steps:

- **Sweep:** each step's parts slide in along their insertion direction, every 0.5 mm, against everything already fitted. Any overlap above 0.05 mm³ fails.
- **Key check:** a 40 mm hex key or bit is laid along every screw.

All steps are clear, and every key reaches (`cad/checks.txt`, "assembly"). The fits, press forces and backlash are in `checks/gear_check_steel.txt`.

**Not run:** a real metal build.

**Load limit: about 5 N·m continuous, 8 N·m short peaks.** The C45 gears are not hardened (`decisions.md` §1).

## What arrives from the vendor

The vendor drills and reams two pairs with the parts fitted. Each pair stays together.

| Pair | State on arrival |
|---|---|
| Housing (15) + ring-1 (16) | Ring-1 shrunk into the warm housing (K6). 2 × Ø3 H7 radial holes reamed through both, at 45° and 225° |
| Cartridge (33) + ring-2 (49) | Ring-2 is a selective slip fit in the Ø85 bore. 2 × Ø3 H7 radial holes reamed through both, at 22.5° and 202.5°. Ring-2 comes back out for cleaning |

Wash both pairs free of chips before any bearing goes near them.

## Before you start

1. **Measure the fits that matter.** Each should match the drawing:
   - each 61813 outer ring in the cartridge Ø85 bore (+0.003 to +0.010 over the larger bearing);
   - the Ø88 spigot in the housing (slides by hand);
   - a planet pin in a carrier front-half hole (slides by hand, H7);
   - each planet bore Ø12 N6.

   Use the caliper numbers in each gear table (Wk span, or Mi between pins) to accept the gears.
2. **Sun-1 rotor holes are drilled at fitting** (step 5a). The vendor marks the centres only. The model and drawing use M3 on Ø31 (the Rev 1.4 pattern). The motor reads about Ø30.5, and no datasheet gives the circle.
3. **Lead angle:** stand the motor on its stator face and note where the phase-lead cover leaves the rear face, measured from one stator hole. The plate has 8 stator positions, 45° apart, and the lead slot is an arc from 145° to 215°. Pick the position that puts the lead cover inside the arc.
4. **Pins:** the planet pins are cut from Ø8 h6 hardened ground shaft (3 × 17, 3 × 23). Grind a 0.3 × 45° lead-in on the end that goes in first.

## Bench sub-assemblies

| # | Step | From | Tool, torque | Checked |
|---|---|---|---|---|
| 1 | Rear plate (PETG) on the bench, motor face up | — | — | |
| 2 | Shim pack (8 holes) onto the plate | front | — | clear |
| 3 | Motor onto the shims, in the position from "Before you start" step 3 | front | — | clear |
| 4 | 4 × M4 × 12 countersunk, through the plate counterbores into the motor | **rear** | 2.5 hex, ≤ 2.0 N·m, Loctite 243 | key reaches |
| 5a | **Transfer-drill sun-1:**<ol><li>Set sun-1 on the rotor hub, its Ø3.5 bore over the Ø2.9 stub.</li><li>Hold it centred, with a 0.3 mm shim strip around the stub if needed.</li><li>Spot through the 4 rotor threads with an M3 transfer punch.</li><li>Take it off. Drill Ø3.2 and countersink Ø6.4 × 90° from the flange front face. Deburr.</li></ol> | front | M3 transfer punch, drill | — |
| 5 | Sun-1 onto the rotor hub | front | — | clear |
| 6 | 4 × M3 × 6 ISO 10642 into the rotor | front | 2.0 hex, 1.0 N·m, Loctite 243 | key reaches |
| 7 | Carrier-1 rear half on the bench. Planet-1 gears with HK0810 cups and both washers onto it | front | — | clear |
| 8 | Planet-1 pins pressed through the planets into the rear half (R7), **chamfered end first**. Press until the pin is flush with the rear face. Use a guide bush over the pin so it goes in square, and support under each hole | front | arbor press, guide bush, flat stop | clear |
| 9 | Carrier-1 front half (with sun-2) slides onto the pin ends (H7). It must go on by hand. If it does not, a pin is tilted: stop and re-press it | front | — | clear |
| 10 | 3 × M3 × 10 countersunk into the posts | front | 2.0 hex, 1.2 N·m, Loctite 243 | key reaches |
| 11 | Carrier-2 rear half:<ul><li>Press the rear 61813-2Z onto the Ø65 hub **from the rear**, pushing on the inner ring only.</li><li>Press the planet-2 pins in from the front onto the 1.0 shoulder **with a stop**, supported on a ring that fits inside the rear groove (Ø42–Ø59). The press force is up to about 7 kN (`checks/gear_check_steel.txt`); the 1.0 mm shoulder must not take that as an over-press.</li><li>Add the planet-2 gears, cups and washers.</li></ul> | as noted | press, stop, support ring | clear |
| 12 | Carrier-2 front half, arm face down: press the front 61813-2RS1 onto the hub from the rear (inner ring only). The homing magnet goes in its Ø3 hole with structural epoxy | rear | press, epoxy | clear |
| 13 | Cartridge on the bench. Press the 2 × Ø4 cartridge dowels in from the rear. Slide ring-2 into the Ø85 bore from the front, lining up its reamed holes with the cartridge's | front | — | clear |
| 14 | 2 × Ø3 × 5 ring-2 dowels into the reamed holes, flush to 0.1 below the Ø88 spigot | radial | small press or soft drift | key reaches |
| 15 | Carrier-2 rear sub-assembly into the cartridge **from the rear**: the planets find ring-2 | rear | turn it slowly | clear |
| 16 | Carrier-2 front sub-assembly in **from the front**. It slides over the three pin ends (H7) while its bearing enters the Ø85 bore. Start the bearing square first; the pins have lead-ins | front | — | clear |
| 17 | 3 × M4 × 16 socket head | front | 3.0 hex, **4.0 N·m exactly**, Loctite 243 | key reaches |

## Into the housing

| # | Step | From | Tool, torque | Checked |
|---|---|---|---|---|
| 18 | Housing with ring-1 already fitted (vendor pair) on the bench, front up | — | — | |
| 19 | 2 × Ø3 × 8 ring-1 dowels into the radial reamed holes from outside, with **Loctite 638**. Each ends 2.48 mm below the housing outside | radial | small press or soft drift | key reaches |
| 20 | Carrier-1 rear thrust washer Ø55/47 onto the partition face | front | grease | clear |
| 21 | Motor sub-assembly into the rear bore until the rim seats. Line up the cable groove (0°) and the lead groove (180°) with the housing notches | **rear** | — | clear |
| 22 | 8 × M3 × 8 countersunk, radial, into the PETG plate | outside | 2.0 hex, 0.8 N·m, Loctite 243 | key reaches |
| 23 | Carrier-1 sub-assembly: the planets find sun-1 and ring-1. Both stages have (z_sun + z_ring) / 3 as an integer (36 and 30), so a slow turn of the motor lets them drop in. You can see this from the front | front | turn the rotor | clear |
| 24 | Carrier-1 front thrust washer Ø40/24 | front | grease | clear |
| 25 | **Wave spring onto ring-1, only now.** The planet-1 tips reach r 36.80 and the spring bore is r 36.58, so a spring fitted before carrier-1 gets scraped | front | — | clear |
| 26 | Cartridge sub-assembly onto the housing:<ul><li>The Ø88 spigot (G7/h6, slides) enters first.</li><li>Then the 2 Ø4 dowels find their slots.</li><li>Then sun-2 finds the three planet-2 gears, which you cannot see: push lightly and turn the arm flange until it drops.</li></ul>The rear outer ring lands on the wave spring | front | turn the output | clear |
| 27 | 8 × M3 × 10 socket head, cartridge to housing | front | 2.5 hex, 1.2 N·m, Loctite 243 | key reaches |
| 28 | Front cover with the hall sensor. Its 8 × Ø6.2 holes line up over the cartridge screws | front | — | clear |
| 29 | 8 × M2.5 × 6 countersunk. Tighten evenly in a cross pattern. They compress the wave spring to its 2.65 mm work height, about 244 N in total (Rev 1.6 calc §11) | front | T8, 0.8 N·m, Loctite 222 | key reaches |
| 30 | Encoder board on its bosses | rear | — | clear |
| 31 | 4 × M3 × 5 button heads | rear | 2.0 hex, about 0.4 N·m | key reaches |
| 32 | Encoder lid | rear | — | clear |
| 33 | 4 × M2 × 4 countersunk | rear | T6 / PH0, hand tight | key reaches |

**Between steps 27 and 29,** the front 61813 outer ring is not held, and the wave spring pushes the carrier-2 stack forward. **Do not run the motor before the cover is on.**

## The hard steps, scored

The collision check above cannot see force, blind work or how many things must line up at once. These are the steps that cost the time on the Rev 1.6 print, and what Rev 1.7 changes about them.

| Step | At once | Blind | Fit force (steel) | Rev 1.7 change |
|---|---|---|---|---|
| 26: cartridge onto the housing | spigot, 2 dowels, 3 planet meshes, spring | meshes only | spigot slides (+0.012 to +0.069) | Engage in order: spigot, then dowels, then the gears. Still the hardest step |
| 16: carrier-2 front half | bearing OD + 3 pins | no | H7 pins slide; bearing OD +0.003/+0.040 | Pin lead-ins, bearing started first |
| 8 / 11: pins into the rear halves | 1 per pin | no | R7: up to about 7 kN | Guide bush, flat stop, groove support ring |
| 9: carrier-1 front half | 3 pins | no | H7, slides | Goes on by hand or a pin is tilted (a test, not a hammer) |
| 23: carrier-1 into the housing | 6 meshes | no | gears: worst-case backlash +0.036 | 0.08 mm backlash per mesh (was 0.05) |
| 19: ring-1 dowels | 2 | no | m6 in reamed H7 | Vendor-reamed, radial from outside; no 41.5 mm deep slots |

## With everything fitted (service)

| Screws | Reachable? |
|---|---|
| Cartridge (34), through the cover holes | yes |
| Carrier-2 (43), from the arm face | yes |
| Cover (47) | yes |
| Radial plate (9) | yes |
| Lid (2) | yes |

To take the gearbox out of the housing, remove the 8 cartridge screws through the cover. The cover stays on and keeps the bearing preload.

## Not checked

- **Hand room around a part:** the model checks a 40 mm straight key, not a finger or a press tool.
- **Wire routing:** the phase leads and the encoder and hall cables are shown only as the slots they pass through.
- **The homing magnet in a C45 flange:** steel can drain the magnet's field. Test the hall trigger at 1.4 mm on a C45 scrap first.
- **A real build:** none yet.
