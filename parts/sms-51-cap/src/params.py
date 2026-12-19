"""Nominal dimensions and pinned FDM tolerances for the SMS 51 mm sanitary cap (units: mm)."""

from __future__ import annotations

# =============================================================================
# 1. NOMINAL PARAMETERS (mating standard & artwork sizing, mm)
# =============================================================================
SMS_NOMINAL_DN: float = 51.0         # mm — SMS 51 mm sanitary pipe standard (2-inch)
FLATTEN_Z_MAX: float = 0.80          # mm — flatten bottom-zone vertices below this Z to Z = 0.0
FLATTEN_R_MAX: float = 34.0          # mm — radial limit of the flat bottom face
LOGO_MAX_WIDTH: float = 54.0         # mm — max width of centered logo inlay on bottom face

# =============================================================================
# 2. PINNED FDM PROCESS PARAMETERS (validated on Creality K2 + CFS, mm)
# =============================================================================
NOZZLE: float = 0.40                 # mm — nozzle diameter
LAYER_HEIGHT: float = 0.20           # mm — print layer height
LINE_WIDTH: float = 0.42             # mm — nominal extrusion line width

# Face-down multicolor inlay settings (CFS on PEI plate, Z = 0.00..0.40 mm)
INLAY_LAYERS: int = 2
LOGO_INLAY_DEPTH: float = INLAY_LAYERS * LAYER_HEIGHT  # 0.40 mm
CUTTER_Z_EXTRA: float = 0.05                           # mm — boolean overshoot below Z = 0
LOGO_SMOOTH_SIGMA: float = 0.0                         # preserve crisp contourpy marching squares
LOGO_UPSAMPLE_FACTOR: int = 1
LOGO_SIMPLIFY_TOL_MM: float = 0.015                    # mm — gentle contour simplification
LOGO_MIN_POLY_AREA_MM2: float = 0.005                  # mm^2 — filter tiny dust polygons
