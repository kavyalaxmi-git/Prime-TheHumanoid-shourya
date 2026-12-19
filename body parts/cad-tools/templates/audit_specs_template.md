# <Part>: specifications and audit

Source: `<file>.step` (master). Audit files: `audit/` (made by `body parts/cad-tools/cli/audit_step.py`). Every number below comes from a script in `audit/`. Numbers marked *estimate* or *assumed* are not measurements.

## 1 Verdict

| Question | Answer |
|---|---|
| Works as drawn? | |
| Feasible to build? | |
| Torque, metal build | peak / rated N·m, limited by |
| Torque, PLA build | peak / rated N·m |
| Blocking issues | count, see §7 |

## 2 Physical stats

| Item | Value | Note |
|---|---|---|
| Envelope | Ø × L | |
| Mass, metal build | kg | with motor |
| Mass, print build | kg | |
| Output interface | bolt pattern | |
| Mount interface | bolt pattern | |

## 3 Motor

`python "body parts/cad-tools/cli/calc.py" motor --torque <T>`

## 4 Reducer (one table per stage)

`python "body parts/cad-tools/cli/calc.py" cycloid ...` / `planetary ...` / `cycloid_check.py`

| Item | Stage 1 | Stage 2 |
|---|---|---|
| Ratio | | |
| Pins / teeth | | |
| Eccentricity / module | | |
| K1 / contact ratio | | |

## 5 Output performance

`python "body parts/cad-tools/cli/calc.py" actuator --stage ... --torque ...`

## 6 Torque capacity

| Element | Peak N·m | Rated N·m | Basis |
|---|---|---|---|

## 7 Findings

| # | Severity | Finding | Measured | Wanted | Fix |
|---|---|---|---|---|---|

## 8 Must change for the metal build

## 9 Part measurements

From `audit/parts.md`.

## 10 Clearances and contacts

From `audit/clash.md` and `audit/mating.md`.
