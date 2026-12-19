"""Baseline FDM printer and slicer profile constants (mm).

Note: These values serve as repository defaults. Every part MUST explicitly pin
its validated tolerances inside `parts/<part-name>/src/params.py` so future
adjustments here never alter already-tested parts.
"""

NOZZLE: float = 0.40                 # mm — standard brass/hardened nozzle diameter
LAYER_HEIGHT: float = 0.20           # mm — baseline layer height
LINE_WIDTH: float = 0.42             # mm — nominal extrusion line width

CLEARANCE_TIGHT: float = 0.15        # mm — press / firm snap fit
CLEARANCE_NORMAL: float = 0.22       # mm — sliding / comfortable fit
CLEARANCE_LOOSE: float = 0.30        # mm — threads / generous clearance

ELEPHANT_FOOT_CHAMFER: float = 0.40  # mm — 45 deg bottom chamfer at Z = 0
CUTTER_Z_EXTRA: float = 0.05         # mm — downward overshoot to avoid coplanar skins at Z = 0
