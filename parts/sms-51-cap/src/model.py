"""Mesh preparation and face-down multicolor logo inlay builder for the SMS 51 mm cap."""

from __future__ import annotations

from pathlib import Path

import manifold3d
import numpy as np
import trimesh

from common.mesh_ops import (
    manifold_to_trimesh,
    shapely_to_cross_section,
    trimesh_to_manifold,
)
from common.vectorize import (
    alpha_field_to_multipolygon,
    orient_two_color_polygons,
    segment_two_color_png,
)
import params as p


def prepare_flat_cap_base(base_stl_path: Path) -> manifold3d.Manifold:
    """Load a base SMS 51 mm cap STL, flatten its central bottom face to Z = 0, and union shells."""
    mesh_in = trimesh.load(str(base_stl_path), force="mesh")
    if not isinstance(mesh_in, trimesh.Trimesh):
        raise ValueError(f"Could not load a valid mesh from {base_stl_path}")

    verts = mesh_in.vertices.copy()
    radii = np.hypot(verts[:, 0], verts[:, 1])
    flat_mask = (verts[:, 2] < p.FLATTEN_Z_MAX) & (radii < p.FLATTEN_R_MAX)
    verts[flat_mask, 2] = 0.0
    flat_mesh = trimesh.Trimesh(vertices=verts, faces=mesh_in.faces.copy(), process=False)

    print(
        f"[Base STL] Loaded vertices: {len(verts):,} | "
        f"Flattened to Z=0.0: {int(np.sum(flat_mask)):,}"
    )

    # Cleanly union touching sub-shells in manifold3d to eliminate internal seams
    components = flat_mesh.split(only_watertight=False)
    man_base: manifold3d.Manifold | None = None
    for comp in components:
        man_comp = trimesh_to_manifold(comp)
        man_base = man_comp if man_base is None else (man_base + man_comp)

    if man_base is None:
        raise RuntimeError(f"No valid solid components found in {base_stl_path}")
    return man_base


def build_cap_with_optional_logo(
    base_stl_path: Path,
    logo_path: Path | None = None,
) -> tuple[trimesh.Trimesh, dict[str, trimesh.Trimesh], float]:
    """Build flattened SMS 51 mm cap and optional 2-color face-down flush inlays.

    Returns (cap_base_mesh, inlays_dict, original_flat_base_volume).
    """
    man_base_flat = prepare_flat_cap_base(base_stl_path)
    vol_base_flat = float(man_base_flat.volume())

    if logo_path is None:
        return manifold_to_trimesh(man_base_flat), {}, vol_base_flat

    alpha_primary, alpha_secondary = segment_two_color_png(logo_path)
    raw_primary = alpha_field_to_multipolygon(
        alpha_primary,
        smooth_sigma=p.LOGO_SMOOTH_SIGMA,
        upsample_factor=p.LOGO_UPSAMPLE_FACTOR,
    )
    raw_secondary = alpha_field_to_multipolygon(
        alpha_secondary,
        smooth_sigma=p.LOGO_SMOOTH_SIGMA,
        upsample_factor=p.LOGO_UPSAMPLE_FACTOR,
    )

    # Horizontally mirrored (x -> -x) for face-down CFS printing on PEI plate (Z = 0)
    poly_primary, poly_secondary = orient_two_color_polygons(
        raw_primary,
        raw_secondary,
        target_width_mm=p.LOGO_MAX_WIDTH,
        mirror_x=True,
        simplify_tol_mm=p.LOGO_SIMPLIFY_TOL_MM,
        min_area_mm2=p.LOGO_MIN_POLY_AREA_MM2,
    )

    inlays_man: dict[str, manifold3d.Manifold] = {}
    cutter_sections: list[manifold3d.CrossSection] = []

    for key, poly in [("primary", poly_primary), ("secondary", poly_secondary)]:
        if not poly.is_empty:
            cs = shapely_to_cross_section(poly)
            inlays_man[f"sms51_logo_{key}.stl"] = cs.extrude(p.LOGO_INLAY_DEPTH)
            cutter_sections.append(cs)

    if not cutter_sections:
        raise RuntimeError(f"Vectorization produced empty geometry for {logo_path}")

    combined_cs = cutter_sections[0]
    for cs in cutter_sections[1:]:
        combined_cs = combined_cs + cs

    # Extend cutter downward by -CUTTER_Z_EXTRA to pierce Z = 0 cleanly without coplanar skins
    man_cutter = combined_cs.extrude(p.LOGO_INLAY_DEPTH + p.CUTTER_Z_EXTRA).translate(
        [0.0, 0.0, -p.CUTTER_Z_EXTRA]
    )
    man_base_final = man_base_flat - man_cutter

    cap_base = manifold_to_trimesh(man_base_final)
    inlays_mesh = {name: manifold_to_trimesh(man) for name, man in inlays_man.items()}
    return cap_base, inlays_mesh, vol_base_flat
