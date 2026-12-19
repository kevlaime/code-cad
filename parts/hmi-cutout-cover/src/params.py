"""Nominal dimensions and pinned FDM tolerances for the HMI cutout cover (units: mm).

2-piece tool-less sandwich blanking cover with split-pin snap-fit columns for
a standard 7-inch HMI panel cutout (195 x 141 mm) in ~1.8 mm sheet metal.
"""

from __future__ import annotations

# =============================================================================
# 1. NOMINAL PARAMETERS (mating cutout & functional geometry, mm)
# =============================================================================
HMI_CUTOUT_W: float = 195.0           # mm — stainless-steel panel cutout width (X)
HMI_CUTOUT_H: float = 141.0           # mm — stainless-steel panel cutout height (Y)
PANEL_SHEET_T: float = 1.80           # mm — nominal sheet-metal panel thickness

# Piece A — Exterior front frame
FRAME_OUTER_W: float = 225.0          # mm — outer bezel width (15 mm overlap/side)
FRAME_OUTER_H: float = 171.0          # mm — outer bezel height (15 mm overlap/side)
FRAME_OUTER_R: float = 8.0            # mm — outer corner fillet radius in XY
FRAME_T: float = 3.20                 # mm — front frame plate thickness (16 layers)

FRAME_WIN_W: float = 166.0            # mm — inner viewing window width (29.5 mm border)
FRAME_WIN_H: float = 112.0            # mm — inner viewing window height
FRAME_WIN_R: float = 6.0              # mm — inner window corner radius

# Perimeter half-cylinder accent molding (separate body on Z = 3.2..6.2 mm)
MOLD_CENTER_W: float = 211.0          # mm — molding centerline width
MOLD_CENTER_H: float = 157.0          # mm — molding centerline height
MOLD_CENTER_R: float = 6.0            # mm — molding centerline corner radius
MOLD_WIDTH: float = 6.0               # mm — semicircle base width
MOLD_HEIGHT: float = 3.0              # mm — semicircle radius (Z = 3.2..6.2 mm)

# Outer envelope of the 6 split-pin columns inside the 195 x 141 mm cutout
PIN_ENVELOPE_W: float = 193.8         # mm — X in [-96.9, +96.9] (0.6 mm clearance/side)
PIN_ENVELOPE_H: float = 138.0         # mm — Y in [-69.0, +69.0] (1.5 mm clearance/side)
PIN_TOP_X_OFFSET: float = 52.0        # mm — X centers for top/bottom pin pairs

# Split-pin column nominal geometry
BASE_LEN: float = 18.0                # mm — press-fit base length along edge
BASE_WID: float = 4.0                 # mm — flat print thickness (Z = 0..4 mm lying flat)
BASE_DEPTH: float = 1.80              # mm — engagement depth into rear frame pockets
BASE_CHAMFER: float = 0.25            # mm — lead-in chamfer at base bottom corners

PIN_DIA: float = 6.0                  # mm — cylindrical shaft diameter (R = 3.0 mm)
PIN_HEIGHT: float = 5.5               # mm — protrusion from frame rear face
PIN_ROOT_FILLET_R: float = 3.5        # mm — root reinforcement radius at h = 0.0
PIN_ROOT_FILLET_H: float = 0.5        # mm — root reinforcement taper height
PIN_ROOT_EMBED: float = 0.40          # mm — overlap into base for clean boolean union
PIN_SLOT_W: float = 1.2               # mm — central flex slot width
PIN_SLOT_DEPTH: float = 4.5           # mm — flex slot depth from tip (h = 1.0..5.5 mm)
PIN_COLLAR_DIA: float = 6.6           # mm — retention barb peak diameter
PIN_COLLAR_H_FROM_SHEET: float = 2.8  # mm — collar peak height past panel inner face
PIN_COLLAR_RAMP_OFFSET: float = 2.55  # mm — ramp start offset past panel inner face
PIN_COLLAR_PEAK_FLAT: float = 0.15    # mm — crest flat length for print strength
PIN_TIP_DIA: float = 5.2              # mm — conical lead-in tip diameter

# Piece B — Rear locking plate (printed face-down on Z = 0 for PEI finish / CFS inlay)
REAR_W: float = 206.0                 # mm — rear plate width
REAR_H: float = 152.0                 # mm — rear plate height
REAR_R: float = 6.0                   # mm — rear plate corner radius
REAR_T: float = 3.60                  # mm — rear plate thickness (18 layers)
HOLE_NARROW_H: float = 2.60           # mm — bearing bore depth (Z = 0.0..2.6 mm)

# Optional multicolor logo inlay
LOGO_TARGET_W: float = 130.0          # mm — centered within 166 x 112 mm front window

# Print bed grid layout for the 6 split-pin columns (lying flat on Z = 0)
PIN_GRID_DX: float = 24.0             # mm — X pitch (6.0 mm gap)
PIN_GRID_DY: float = 14.0             # mm — Y pitch (6.7 mm gap)

# Quick validation test prints
TEST_HOLE_PLATE_SIZE: float = 32.0    # mm — single stepped-hole snap-fit coupon
TEST_FRAME_OUTER_W: float = 221.0     # mm — lightweight pocket-fit check frame
TEST_FRAME_OUTER_H: float = 167.0     # mm
TEST_FRAME_OUTER_R: float = 8.0       # mm
TEST_FRAME_INNER_W: float = 179.0     # mm — leaves >= 3.3 mm closed inner walls
TEST_FRAME_INNER_H: float = 123.0     # mm
TEST_FRAME_INNER_R: float = 6.0       # mm
TEST_FRAME_T: float = 2.40            # mm — 0.6 mm closed backing behind 1.8 mm pockets

# =============================================================================
# 2. PINNED FDM PROCESS PARAMETERS (validated on Creality K2 + CFS, mm)
# =============================================================================
NOZZLE: float = 0.40                  # mm — nozzle diameter
LAYER_HEIGHT: float = 0.20            # mm — print layer height
LINE_WIDTH: float = 0.42              # mm — nominal extrusion line width

# Pinned clearances for this validated design
CLEARANCE_POCKET_PER_SIDE: float = 0.10  # mm — press-fit clearance per side in blind pockets
HOLE_NARROW_DIA: float = 6.25            # mm — +0.25 mm diametral clearance over Ø 6.0 mm shaft
HOLE_WIDE_DIA: float = 7.00              # mm — +0.40 mm diametral clearance over Ø 6.6 mm barb

# Derived pocket dimensions (18.2 x 4.2 x 1.8 mm)
POCKET_LEN: float = BASE_LEN + 2.0 * CLEARANCE_POCKET_PER_SIDE
POCKET_WID: float = BASE_WID + 2.0 * CLEARANCE_POCKET_PER_SIDE
POCKET_DEPTH: float = BASE_DEPTH

# Derived pin axial heights and XY placements
PIN_COLLAR_RAMP_START: float = PANEL_SHEET_T + PIN_COLLAR_RAMP_OFFSET
PIN_COLLAR_PEAK_H0: float = PANEL_SHEET_T + PIN_COLLAR_H_FROM_SHEET
PIN_COLLAR_PEAK_H1: float = PIN_COLLAR_PEAK_H0 + PIN_COLLAR_PEAK_FLAT
PIN_INSET_FROM_ENV: float = BASE_WID / 2.0
PIN_X_SIDE: float = PIN_ENVELOPE_W / 2.0 - PIN_INSET_FROM_ENV   # 94.9 mm
PIN_Y_TOP: float = PIN_ENVELOPE_H / 2.0 - PIN_INSET_FROM_ENV    # 67.0 mm

# (edge, cx, cy, long_axis) for the 6 pockets / split-pin columns / stepped holes
PIN_PLACEMENTS: list[tuple[str, float, float, str]] = [
    ("top",    -PIN_TOP_X_OFFSET, +PIN_Y_TOP,  "x"),
    ("top",    +PIN_TOP_X_OFFSET, +PIN_Y_TOP,  "x"),
    ("bottom", -PIN_TOP_X_OFFSET, -PIN_Y_TOP,  "x"),
    ("bottom", +PIN_TOP_X_OFFSET, -PIN_Y_TOP,  "x"),
    ("left",   -PIN_X_SIDE,        0.0,        "y"),
    ("right",  +PIN_X_SIDE,        0.0,        "y"),
]

# Face-down multicolor inlay settings
INLAY_LAYERS: int = 2
LOGO_INLAY_DEPTH: float = INLAY_LAYERS * LAYER_HEIGHT  # 0.40 mm (Z = 0.00..0.40 mm)
CUTTER_Z_EXTRA: float = 0.50                           # mm — boolean overshoot below Z = 0
LOGO_UPSAMPLE_FACTOR: int = 4
LOGO_SMOOTH_SIGMA: float = 0.55
LOGO_SIMPLIFY_TOL_MM: float = 0.035
LOGO_MIN_POLY_AREA_MM2: float = 0.05

# Mesh tessellation resolution
ARC_SEGMENTS: int = 32
MOLD_PROFILE_SEGMENTS: int = 24
CYL_SEGMENTS: int = 64
SLOT_ARC_SEGMENTS: int = 25
