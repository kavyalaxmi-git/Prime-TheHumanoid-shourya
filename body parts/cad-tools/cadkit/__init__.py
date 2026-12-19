"""cadkit: shared CAD, audit and engineering library for the Prime humanoid.

Pure-maths modules (run on any Python 3 with numpy):
    materials, report, contact, beams, bearings, fasteners, gears, cycloid,
    motor, fits, actuator
Kernel modules (need CadQuery/OCP: D:/VAYN-CAD-env/venv/Scripts/python.exe):
    stepio, occ, features, clash, section, export, printing
Optional:
    mesh (manifold3d), f3d (zstandard: anaconda python)

Use from a script anywhere in the repo:
    import sys; sys.path.insert(0, r"F:/Projects/Prime-TheHumanoid/body parts/cad-tools")
    from cadkit import bearings, report
"""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # .../body parts/cad-tools
BODY_PARTS = os.path.dirname(ROOT)
REPO = os.path.dirname(BODY_PARTS)
