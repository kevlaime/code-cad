# SMS 51 mm Sanitary Pipe Cap (`sms-51-cap`)

Parametric preparation and **face-down multicolor logo inlay** pipeline for an **SMS 51 mm (2-inch) sanitary threaded pipe cap**, oriented for clean PEI bed texture on **Creality K2 + CFS / Creality Print / OrcaSlicer**.

> **Roadmap note:** This part currently post-processes an input SMS 51 mm cap `.stl` mesh (`--base-stl`) using exact `manifold3d` booleans to flatten the bottom face (`Z = 0`) and embed an optional 2-color flush inlay. A standalone B-Rep (`build123d`) parametric SMS 51 mm thread generator is planned so no external base mesh is required.

---

## Build Commands

Run from the repository root:

```powershell
# Flatten a base SMS 51 mm cap STL (plain / unbranded)
python parts/sms-51-cap/src/build.py --base-stl path/to/sms51_cap.stl

# Embed a custom 2-color RGBA PNG logo flush on the bottom face (Z = 0.00..0.40 mm)
python parts/sms-51-cap/src/build.py --base-stl path/to/sms51_cap.stl --logo path/to/your-logo.png
```

Generated `.stl` files are written to `parts/sms-51-cap/dist/` (gitignored):
- `sms51_cap_base.stl`: Flattened cap body with exact boolean pocket for the inlay (when `--logo` is provided).
- `sms51_logo_primary.stl` & `sms51_logo_secondary.stl`: Horizontally mirrored 2-color inlay bodies (`Z = 0.00..0.40 mm`) sharing the exact `(0, 0, 0)` origin for CFS multi-part import.

---

## Key Parameters (`src/params.py`)

| Parameter | Value | Description |
| :--- | :--- | :--- |
| `SMS_NOMINAL_DN` | `51.0 mm` | SMS 51 mm sanitary pipe standard |
| `FLATTEN_Z_MAX` | `0.80 mm` | Flattens central bottom-face vertices (`Z < 0.80 mm`, `r < 34.0 mm`) to `Z = 0.000` |
| `LOGO_MAX_WIDTH` | `54.0 mm` | Max centered artwork width on bottom face |
| `NOZZLE` / `LAYER_HEIGHT` | `0.40 mm` / `0.20 mm` | Baseline FDM nozzle and layer height |
| `LOGO_INLAY_DEPTH` | `0.40 mm` | `2 × 0.20 mm` layers (use `3` layers for translucent light filaments) |
| `CUTTER_Z_EXTRA` | `0.05 mm` | Downward boolean overshoot below `Z = 0` to eliminate coplanar skins |

---

## Recommended Print Settings (Creality Print / OrcaSlicer)

- **Material:** PETG (recommended for industrial/washdown durability) or PLA
- **Nozzle / Layer Height:** `0.40 mm` nozzle, `0.20 mm` layer height
- **Orientation:** Print **face-down** (`Z = 0` on textured PEI plate) so the embedded logo picks up the PEI texture and threads print upward cleanly without supports.
- **CFS Multicolor Import:** Select `sms51_cap_base.stl`, `sms51_logo_primary.stl`, and `sms51_logo_secondary.stl` together and import as a **single multi-part object** in Creality Print, then assign each filament slot.
- **Supports / Brim:** None required.
- **Walls / Infill:** `3–4` perimeters, `20%` gyroid infill.

---

## Physical Test Log

- **Production build:** Verified watertight (`0.000000 mm³` inter-body overlap, `< 0.001 mm³` volume conservation diff) and actively printed on Creality K2 + CFS.
