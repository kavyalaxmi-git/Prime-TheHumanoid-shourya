"""Machine paths and project-wide constants (agent-guide/humanoid-cad-gates.md)."""

OCP_PYTHON = "D:/VAYN-CAD-env/venv/Scripts/python.exe"      # cadquery 2.8, OCP, manifold3d, lib3mf, matplotlib
F3D_PYTHON = "C:/Users/Sheshank Gahlawat/anaconda3/python.exe"  # has zstandard for .f3d archives

# printer: Bambu P2S 256 mm cube, 5 mm kept clear each side
BED = 246.0
BED_Z = 246.0
NOZZLE = 0.4
PERIMETER = 0.45
WALL_MIN = 1.35            # wall that holds a screw, slide or load (3 perimeters)
WALL_DECOR = 0.9           # decorative rib (2 perimeters)
OVERHANG_DEG = 45.0        # max lean from vertical without support
MIN_SOLID_MM3 = 10.0       # each printed part is one solid above this

# fits proven on this printer (per side unless noted)
CLEAR_PETG = 0.30          # PETG plug in a pocket
SLIDE_PLA = 0.45           # PLA slide
M3_CLEAR = 3.4             # M3 through a printed part (diameter)

# tessellation for STL/3MF from B-rep
TESS_TOL, TESS_ANG = 0.01, 0.15
