# Parametric 3D Parts (Code-CAD for FDM Printing)

Open-source collection of functional, parametric 3D-printable parts generated with Python (**Code-CAD**), engineered for support-free FDM printing and multicolor workflows (**Creality Print / CFS / OrcaSlicer**).

All engineering conventions, DFM rules, and automated geometry checks are documented in [`AGENTS.md`](AGENTS.md).

---

## Parts Catalog

| Part | Description | Suggested Material | Multicolor (CFS) | Folder |
| :--- | :--- | :--- | :---: | :--- |
| `hmi-cutout-cover` | Tool-less 2-piece sandwich blanking cover with split-pin snap-fits for 195 × 141 mm HMI panel cutouts | PETG / PLA | Optional | [`parts/hmi-cutout-cover`](parts/hmi-cutout-cover/) |
| `sms-51-cap` | Threaded SMS 51 mm sanitary pipe cap with optional flush face-down multicolor logo inlay | PETG / PLA | Optional | [`parts/sms-51-cap`](parts/sms-51-cap/) |

---

## Repository Structure

```text
.
├── AGENTS.md          # Global Code-CAD, DFM, and validation guidelines
├── .gitignore         # Ignores **/dist/, private/, environments, and temp files
├── pyproject.toml     # Shared Python dependencies
├── README.md          # This catalog index
├── common/            # Reusable utilities (FDM profiles, 3MF export, vectorization, checks)
└── parts/
    └── <part-name>/
        ├── README.md  # Part overview, key parameters, print settings, and test log
        ├── assets/    # Public/generic assets (.svg, .ttf)
        ├── ref/       # Public reference drawings or lightweight meshes (read-only)
        ├── src/       # params.py, model.py, build.py
        └── dist/      # Generated outputs (.3mf, .step, .stl, previews) -> gitignored
```

> **Note on custom logos & private assets:** Parts that support custom logos work plain out of the box or accept your own `.svg`/`.png` file via parameters. Local private logos, branded slicer plates, and proprietary references belong in `private/` (gitignored).

---

## Generating a Part

1. Activate the repository's Python environment (or use your configured Python/FreeCAD interpreter).
2. Run the part's build script from the repository root:

```powershell
python parts/<part-name>/src/build.py
```

3. Verify that all automated geometric checks pass and open the generated files from `parts/<part-name>/dist/` in **Creality Print** (or **OrcaSlicer**).

---

## Adding a New Part

1. Create `parts/<part-name>/` using `kebab-case` with `README.md`, `assets/`, `ref/`, and `src/` (`params.py`, `model.py`, `build.py`).
2. Document the design intent, key parameters, print profile, and physical fit results in `parts/<part-name>/README.md`.
3. Add a row to the **Parts Catalog** table above.
4. Use a part-prefixed commit message (e.g., `my-part: add initial parametric model`). To publish ready-to-print `.3mf` or `.step` files, attach them to a **GitHub Release** tagged `<part-name>/v1.0`.

---

## License

Released under the [MIT License](LICENSE).
