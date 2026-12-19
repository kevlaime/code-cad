# HMI Cutout Cover (`hmi-cutout-cover`)

Parametric, tool-less **2-piece sandwich blanking cover** with **split-pin snap-fit columns** for covering a standard 7-inch HMI cutout (`195 × 141 mm`) in ~`1.8 mm` stainless-steel electrical enclosures — no screws and no glue required.

Designed for support-free FDM printing and optional **face-down multicolor logo inlays** on a PEI plate (**Creality K2 + CFS / Creality Print / OrcaSlicer**).

---

## Assembly Overview

1. **Piece A — Exterior Front Frame + Accent Molding + 6 Split-Pin Columns**
   - `front_frame_base.stl`: `225 × 171 × 3.2 mm` outer bezel (`R = 8 mm`) with `166 × 112 mm` inner viewing window (`R = 6 mm`) and 6 rear blind pockets (`18.2 × 4.2 × 1.8 mm`).
   - `front_frame_molding.stl`: Continuous half-cylinder accent molding (`6.0 mm` wide × `3.0 mm` tall, `Z = 3.2..6.2 mm`) sharing `(0, 0, 0)` origin for multicolor printing with `front_frame_base.stl`.
   - `split_pin_columns_x6.stl`: 6 split-pin snap-fit columns laid flat on their side (`Z = 0.0..4.0 mm`) for zero supports and maximum bending strength along the extrusion lines. Press-fit into the 6 rear blind pockets and pass cleanly through the cutout.
2. **Piece B — Rear Locking Plate (Optional Multicolor Logo Inlay)**
   - `rear_plate.stl`: `206 × 152 × 3.6 mm` rear plate (`R = 6 mm`) with 6 stepped through-holes (`Ø 6.25 mm` bearing bore → `Ø 7.00 mm` snap-lock counterbore). Snaps over the 6 split-pins behind the panel to sandwich the sheet metal cleanly.
   - When `--logo` is provided, embeds a flush `0.40 mm` (2-layer) horizontally mirrored 2-color inlay on `Z = 0` (`rear_logo_primary.stl`, `rear_logo_secondary.stl`) so it prints face-down on the PEI plate and reads upright through the front window.
3. **Quick Fit-Test Coupons**
   - `test_single_hole.stl`: `32 × 32 × 3.6 mm` single stepped-hole coupon to verify split-pin snap-fit click before printing the full plate.
   - `test_fit_frame.stl`: Lightweight hollow frame with identical 6 blind pockets to verify press-fit column clearance and panel cutout fit.

---

## Build Commands

Run from the repository root:

```powershell
# Plain (unbranded) 2-piece cover + test coupons
python parts/hmi-cutout-cover/src/build.py

# With optional 2-color PNG logo inlay (face-down CFS)
python parts/hmi-cutout-cover/src/build.py --logo path/to/your-logo.png

# Quick fit-test coupons only
python parts/hmi-cutout-cover/src/build.py --tests-only
```

Generated `.stl` files are written to `parts/hmi-cutout-cover/dist/` (gitignored).

---

## Key Parameters (`src/params.py`)

| Parameter | Value | Description |
| :--- | :--- | :--- |
| `HMI_CUTOUT_W × HMI_CUTOUT_H` | `195.0 × 141.0 mm` | Nominal stainless-steel panel cutout |
| `PANEL_SHEET_T` | `1.80 mm` | Target sheet-metal panel thickness |
| `FRAME_OUTER_W × FRAME_OUTER_H` | `225.0 × 171.0 mm` | Exterior bezel dimensions (`15 mm` overlap/side) |
| `PIN_ENVELOPE_W × PIN_ENVELOPE_H` | `193.8 × 138.0 mm` | Max outer envelope of assembled 6 pins inside cutout |
| `CLEARANCE_POCKET_PER_SIDE` | `0.10 mm` | Press-fit clearance per side for column bases (`18.0` in `18.2 mm`) |
| `PIN_DIA` / `PIN_COLLAR_DIA` | `6.00 mm` / `6.60 mm` | Split-pin shaft and retention barb diameters |
| `HOLE_NARROW_DIA` / `HOLE_WIDE_DIA` | `6.25 mm` / `7.00 mm` | Stepped locking hole diameters in rear plate |
| `LOGO_INLAY_DEPTH` | `0.40 mm` | `2 × 0.20 mm` layers (adjust to `3` layers for translucent light filaments) |

---

## Recommended Print Settings (Creality Print / OrcaSlicer)

- **Material:** PETG (recommended for elastic split-pin snap-fit durability and panel temperatures) or PLA
- **Nozzle / Layer Height:** `0.40 mm` nozzle, `0.20 mm` layer height
- **Orientation:** All STLs are exported pre-oriented resting on `Z = 0.000`
  - `front_frame_base.stl` + `front_frame_molding.stl`: import together as a single multi-part object (face up)
  - `split_pin_columns_x6.stl`: flat on bed (`Z = 0..4.0 mm`) — **do not rotate upright**
  - `rear_plate.stl` (+ optional `rear_logo_*.stl`): import together face-down on PEI plate (`Z = 0`)
- **Supports / Brim:** None required (0 supports). Optional brim only if printing PETG on a cool bed.
- **Walls / Infill:** `3–4` perimeters, `20–25%` gyroid infill (`100%` walls/infill for `split_pin_columns_x6.stl` for snap strength).

---

## Physical Test Log

- **v1–v2 (superseded):** Single-piece cover with harpoon perimeter clips did not achieve reliable sizing/clamping on the `195 × 141 mm` stainless panel.
- **v3 (current sandwich split-pin system):** Validated virtually with `0.000000 mm³` collision in locked assembly and printed on Creality K2 + CFS (`front` and `rear` plates active in production).
