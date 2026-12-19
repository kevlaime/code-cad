# AGENTS.md — Parametric 3D Design Guidelines (Code-CAD Monorepo for FDM)

This file defines the repository conventions, engineering rules, DFM guidelines, and automated validations for designing, modifying, and maintaining parametric 3D parts in Python for FDM 3D printing (**Creality Print / CFS / OrcaSlicer**).

---

## 1. Global Repository Context

- **Language:** All folder names, code, comments, commit messages, and documentation in the public repository MUST be in **English**.
- **Visibility & IP Protection:** This repository is **Public** (open-source for the community).
  - **NEVER commit proprietary/company logos, client branding, trademarked artwork, or branded `.3mf`/`.stl` print plates.**
  - Store all private/company assets, active branded slicer plates, and obsolete local iterations inside `private/` (which is strictly gitignored).
  - Design every part to work **standalone out of the box** (plain/unbranded by default, or with an optional user-supplied `--logo path/to/logo.svg|png` parameter).
- **Default Printer & Slicer:** `Creality K2 (CFS multicolor) + Creality Print`
- **Baseline Nozzle & Layer Height:** `NOZZLE = 0.40 mm`, `LAYER_HEIGHT = 0.20 mm`
- **Local Python Interpreter:** `<!-- e.g. .venv/Scripts/python.exe or D:\FREECAD\bin\python.exe -->`
- **Part-Specific Context:** Always document each part's goal, mating standard, material, print settings, and physical test log in `parts/<part-name>/README.md`.

---

## 2. Agent Workflow

1. **Clarify critical specifications before modeling:** If essential fit or functional specs are missing, ask before assuming:
   - Mating standards or dimensions (e.g., SMS thread, ISO metric, BSP, Tri-Clamp, HMI cutout size, fasteners).
   - Target material, operating temperature, mechanical loads, or outdoor/chemical exposure.
   - Single-color vs. multicolor (CFS), and which face requires the cleanest surface finish.
2. **Never guess mechanical standards:** When mating with a commercial standard (threads, bearings, heat-set inserts, extrusions), verify exact dimensions or ask for caliper measurements.
3. **Part isolation:** Limit changes to `parts/<part-name>/` when working on a single part. Any addition or change in `common/` must remain backward-compatible so previously validated parts are never broken.
4. **No filename versioning:** Never create `part_v2.py`, `part_final_ok.stl`, etc. Keep stable filenames and rely on Git for version history.
5. **Always build and verify:** No geometric change is complete until `src/build.py` runs cleanly and passes all automated checks in Section 7.

---

## 3. Monorepo Structure & Git Rules

Use `kebab-case` English names for every part folder (e.g., `sms-51-cap`, `hmi-cutout-cover`):

```text
<repo-root>/
├── AGENTS.md                   # Global rules (this file)
├── .gitignore                  # Ignores **/dist/, private/, .venv/, __pycache__/
├── pyproject.toml              # Shared Python dependencies
├── README.md                   # Public parts catalog index
├── common/                     # Reusable utilities shared across parts
│   ├── fdm_profiles.py         # Baseline nozzle, layer heights, and clearances
│   ├── export_3mf.py           # Multi-part / multicolor 3MF export for CFS
│   ├── vectorize.py            # SVG/PNG -> Shapely/Manifold helpers
│   └── checks.py               # Mandatory geometric validations
├── parts/
│   └── <part-name>/
│       ├── README.md           # Part overview, parameters, print profile, and test log
│       ├── assets/             # Public/generic assets only (.svg preferred, .ttf/.otf)
│       ├── ref/                # Public/open reference drawings or lightweight meshes (read-only)
│       ├── src/
│       │   ├── params.py       # Nominal dimensions + pinned FDM tolerances for this part
│       │   ├── model.py        # Modular parametric geometry construction
│       │   └── build.py        # CLI/orchestration, validations, previews, and export
│       └── dist/               # Generated outputs (.3mf, .step, .stl, previews) -> GITIGNORED
└── private/                    # GITIGNORED — NEVER COMMITTED
    ├── brands/                 # Company/client logos (shared across parts without duplication)
    ├── plates/                 # Ready-to-print Creality Print .3mf projects used daily
    ├── ref/                    # Proprietary or heavy third-party STLs/drawings
    └── archive/                # Superseded local iterations kept temporarily for reference
```

### Git & Binary Rules
- **Never commit generated outputs (`**/dist/`) or `private/`:** Python code is the single source of truth; generated `.3mf`, `.step`, and `.stl` files stay gitignored and are reproduced via `build.py`.
- **Ready-to-print community downloads:** Publish generic `.3mf` or `.step` deliverables via **GitHub Releases** tagged per part (e.g., `hmi-cutout-cover/v1.0`).
- **Reference files in `ref/`:** Keep public reference assets lightweight; avoid committing large binary meshes (> ~5–10 MB).
- **Commit message convention:** Prefix commits with the part or module name (e.g., `hmi-cutout-cover: add parametric split-pin snap-fit model`, `common: add multicolor 3mf exporter`).

---

## 4. Geometry Engine Selection (Python Stack)

| Scenario | Preferred Tool | Rule |
| :--- | :--- | :--- |
| **Mechanical / functional parts from scratch** (threads, chamfers, fillets, enclosures, brackets) | **`build123d`** (or `CadQuery` if already in use) | Exact **B-Rep** solid modeling (OpenCASCADE). Never approximate standard mechanical geometry with manual triangles. |
| **Post-processing existing meshes** (editing third-party STLs, heavy mesh booleans, raster reliefs/inlays) | **`manifold3d` + `trimesh` + `shapely`** | Guarantee closed manifold solids before and after every boolean operation. |
| **2D logos, text, and graphics** | **`.svg` / `.ttf` directly** (preferred). If only `.png` exists: `PIL` + `scipy.ndimage` + `contourpy` + `shapely` | Prefer vectors (`.svg`). When vectorizing `.png`, classify connected components by color, use sub-pixel contours, and simplify with `preserve_topology=True`. |

---

## 5. Output Formats & Slicer Handoff

- **Output directory:** Always export into `parts/<part-name>/dist/`.
- **Units:** Always **millimeters (mm)**, explicitly documented in parameter comments.
- **Coordinate system & orientation:**
  - Export every part **already oriented in its real printing orientation**, resting exactly on **`Z = 0.000`**.
  - Center around **`(0, 0)`** in XY unless assembly constraints dictate another origin.
- **File formats:**
  - **Multicolor / multi-part (CFS):** Prefer a **single multi-part `.3mf`** with named bodies and assigned colors preserving relative coordinates. Export aligned separate STLs only when explicitly requested or as fallback.
  - **Single-color mechanical parts:** Export **`.step`** (preferred for Creality Print / OrcaSlicer to preserve exact arcs) and optionally `.3mf`/`.stl`.
  - **Mesh tessellation (B-Rep -> `.stl`/`.3mf`):** Use linear deflection `<= 0.01–0.02 mm` and angular deflection `<= 5°` so cylinders and threads print smoothly.

---

## 6. Parametric Design & DFM Rules (Design for FDM)

### 6.1 Strict Parameter Separation & Stability
In `parts/<part-name>/src/params.py`, always separate two distinct sections. **No magic numbers** inside geometry functions. While `common/fdm_profiles.py` provides suggested defaults, every part MUST **explicitly pin its validated tolerances** in its own `params.py` so future updates to `common/` never alter already-tested parts:

1. **Nominal parameters** (theoretical geometry / mating spec): cutout sizes, diameters, thread pitch, logo width.
2. **FDM process parameters** (printer / nozzle / material dependent):
   - `NOZZLE = 0.40` (mm)
   - `LAYER_HEIGHT = 0.20` (mm)
   - `LINE_WIDTH = 0.42` (mm)
   - `CLEARANCE_TIGHT = 0.15` (mm — press / firm fit)
   - `CLEARANCE_NORMAL = 0.22` (mm — sliding / comfortable fit)
   - `CLEARANCE_LOOSE = 0.30` (mm — threads / generous fit)
   - `ELEPHANT_FOOT_CHAMFER = 0.40` (mm — 45° chamfer at `Z = 0`)

### 6.2 Physical FDM Rules
- **Critical heights:** Express as exact multiples of `LAYER_HEIGHT`.
- **Wall thicknesses:** Express as multiples of `LINE_WIDTH` (minimum `>= 2` perimeters; `>= 1.2 mm` for structural parts).
- **Fine details / text / logos:** Avoid strokes narrower than `1.15 * NOZZLE` (~`0.46 mm` on a 0.4 mm nozzle) so the slicer (Arachne) does not drop them.
- **Bed contact (`Z = 0`):** Use **45° chamfers** on bottom edges instead of rounded fillets (prevents elephant foot and poor first-layer overhangs).
- **Overhangs & support-free design:** Design for **support-free printing** whenever possible:
  - Keep overhangs `<= 45°` from vertical.
  - Use **teardrop profiles** for horizontal holes or **sequential bridging** for counterbores.
- **3D-printed threads:** Include lead-in chamfers, crest/root truncation, and parametric radial clearance (`CLEARANCE_LOOSE`).
- **Mechanical anisotropy:** Account for weak Z-layer adhesion. Print snap-fit clips, pins, and load-bearing tabs flat on their side so extrusion lines run along the bending/tensile axis.

### 6.3 Face-Down Multicolor Inlays (CFS on PEI Plate)
When embedding a flush logo or text on the bottom face (`Z = 0`) for PEI bed texture:
- **Mandatory horizontal mirroring:** Mirror along X (`x -> -x`, keeping `y`) so the artwork reads right-side-up when flipped. Document the coordinate transform explicitly in code.
- **Inlay depth:** Exact multiple of `LAYER_HEIGHT`:
  - `2 * LAYER_HEIGHT` (`0.40 mm`) for dark/opaque filaments.
  - `3 * LAYER_HEIGHT` (`0.60 mm`) for light/translucent filaments (white, yellow, light red) to prevent color bleed-through.
- **Clean boolean subtraction:** Extend the cutter solid downward by `-0.05 mm` (`CUTTER_Z_EXTRA = 0.05`) to pierce `Z = 0` cleanly without residual coplanar skins, keeping the ceiling exact at `Z = INLAY_DEPTH`.
- **Zero overlap:** Guarantee exact 2D color separation via `.difference()` before extrusion, and verify zero 3D intersection volume after extrusion.

---

## 7. Mandatory Automated Validation (Geometry Unit Tests)

Every `parts/<part-name>/src/build.py` must run (directly or via `common/checks.py`) and report these checks before exiting with code `0`. On any failure, raise an explicit error (`raise RuntimeError(...)`):

1. **Solid / mesh integrity:**
   - `is_watertight == True` and `is_volume == True` (or `is_valid()` in B-Rep).
   - Strictly positive volume, no degenerate faces or inverted normals.
2. **Placement & dimensions:**
   - Print bounding box `[X_min..X_max, Y_min..Y_max, Z_min..Z_max]` and overall dimensions `(dx, dy, dz)`.
   - Verify bottom placement: `abs(Z_min) < 1e-3` (no floating or sunken geometry).
3. **Multi-part / multicolor consistency (when applicable):**
   - Pairwise overlap volume between any two bodies `< 1e-4 mm³`.
   - Volume conservation on inlays: `abs(vol_base_final + sum(vol_colors) - vol_base_original) < 1e-2 mm³`.
4. **Visual sanity check (recommended):**
   - For text, mirrored inlays, or new geometries, generate preview renders in `dist/preview_*.png` (bottom view from `-Z` simulating the flipped print + isometric/section view) to verify readability and absence of artifacts.

---

## 8. Part & Catalog Documentation

- When adding a new part, add an entry to the root `README.md` catalog table.
- Keep each `parts/<part-name>/README.md` concise and up to date with:
  - **Overview:** Purpose, application, mating standard/dimensions, and customization options (e.g., optional custom logo).
  - **Build command:** Copy-pasteable command from the repository root.
  - **Key parameters table:** Nominal dimensions and validated clearances.
  - **Print settings (Creality Print / OrcaSlicer):** Suggested material, nozzle, layer height, orientation, supports/brim, infill, walls, and CFS color mapping (if multicolor).
  - **Physical test log:** Real print fit results and tolerance adjustments.
