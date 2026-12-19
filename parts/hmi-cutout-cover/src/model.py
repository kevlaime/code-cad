"""Parametric geometry builders for the 2-piece sandwich HMI cutout cover."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import MultiPolygon, Polygon

from common.mesh_ops import (
    build_revolved_mesh,
    extrude_polygon_z,
    manifold_difference,
    manifold_intersection,
    manifold_union,
    rounded_rect_polygon,
)
from common.vectorize import (
    alpha_field_to_multipolygon,
    orient_two_color_polygons,
    segment_two_color_png,
)
import params as p


# =============================================================================
# PIECE A — FRONT FRAME, HALF-CYLINDER MOLDING & 6 SPLIT-PIN COLUMNS
# =============================================================================
def build_pocket_cutters() -> list[trimesh.Trimesh]:
    """Build 6 blind rear pocket cutters (18.2 x 4.2 x 1.8 mm, Z = -0.5..1.8 mm)."""
    cutters = []
    z0, z1 = -p.CUTTER_Z_EXTRA, p.POCKET_DEPTH
    for _edge, cx, cy, axis in p.PIN_PLACEMENTS:
        sx = p.POCKET_LEN if axis == "x" else p.POCKET_WID
        sy = p.POCKET_WID if axis == "x" else p.POCKET_LEN
        box = trimesh.creation.box(extents=[sx, sy, z1 - z0])
        box.apply_translation([cx, cy, 0.5 * (z0 + z1)])
        cutters.append(box)
    return cutters


def build_front_frame_base() -> trimesh.Trimesh:
    """Build outer front frame with inner viewing window and 6 rear blind pockets."""
    outer = rounded_rect_polygon(p.FRAME_OUTER_W, p.FRAME_OUTER_H, p.FRAME_OUTER_R, p.ARC_SEGMENTS)
    inner = rounded_rect_polygon(p.FRAME_WIN_W, p.FRAME_WIN_H, p.FRAME_WIN_R, p.ARC_SEGMENTS)
    frame_mesh = extrude_polygon_z(outer.difference(inner), 0.0, p.FRAME_T)
    return manifold_difference(frame_mesh, build_pocket_cutters())


def build_half_cylinder_molding() -> trimesh.Trimesh:
    """Build continuous convex half-cylinder perimeter molding on Z = FRAME_T..FRAME_T+MOLD_HEIGHT."""
    hw = p.MOLD_CENTER_W / 2.0
    hh = p.MOLD_CENTER_H / 2.0
    r = p.MOLD_CENTER_R
    tube_r = p.MOLD_HEIGHT
    if r <= tube_r:
        raise ValueError("Molding centerline corner radius must exceed semicircle radius.")

    path_pts = []
    path_nrm = []
    corners = [
        (hw - r, hh - r, 0.0, np.pi / 2.0),
        (-hw + r, hh - r, np.pi / 2.0, np.pi),
        (-hw + r, -hh + r, np.pi, 3.0 * np.pi / 2.0),
        (hw - r, -hh + r, 3.0 * np.pi / 2.0, 2.0 * np.pi),
    ]
    for cx, cy, a0, a1 in corners:
        for a in np.linspace(a0, a1, p.ARC_SEGMENTS + 1, endpoint=True):
            nx, ny = np.cos(a), np.sin(a)
            path_pts.append((cx + r * nx, cy + r * ny))
            path_nrm.append((nx, ny))

    path_pts_arr = np.array(path_pts, dtype=np.float64)
    path_nrm_arr = np.array(path_nrm, dtype=np.float64)
    n_path = len(path_pts_arr)

    thetas = np.linspace(0.0, np.pi, p.MOLD_PROFILE_SEGMENTS + 1, endpoint=True)
    prof_s = tube_r * np.cos(thetas)
    prof_z = p.FRAME_T + tube_r * np.sin(thetas)
    m_prof = len(thetas)

    vertices = np.zeros((n_path, m_prof, 3), dtype=np.float64)
    for i in range(n_path):
        px, py = path_pts_arr[i]
        nx, ny = path_nrm_arr[i]
        vertices[i, :, 0] = px + prof_s * nx
        vertices[i, :, 1] = py + prof_s * ny
        vertices[i, :, 2] = prof_z
    vertices = vertices.reshape(-1, 3)

    faces = []
    for i in range(n_path):
        i_next = (i + 1) % n_path
        row0 = i * m_prof
        row1 = i_next * m_prof
        for j in range(m_prof):
            j_next = (j + 1) % m_prof
            v00, v10, v11, v01 = row0 + j, row1 + j, row1 + j_next, row0 + j_next
            faces.append([v00, v10, v11])
            faces.append([v00, v11, v01])

    mesh = trimesh.Trimesh(vertices=vertices, faces=np.array(faces, dtype=np.int64), process=True)
    trimesh.repair.fix_normals(mesh)
    if not (mesh.is_watertight and mesh.is_volume):
        raise RuntimeError("Perimeter half-cylinder molding is not watertight.")
    return mesh


def build_single_split_pin_column_local() -> trimesh.Trimesh:
    """Build one split-pin snap-fit column in local (a, u, h) coordinates.

    Local axes:
      - a in [-9.0, +9.0]  : press-fit base length along frame edge (18.0 mm)
      - u in [-2.0, +2.0]  : flat print thickness perpendicular to edge (4.0 mm)
      - h in [-1.8, +5.5]  : pin axis (base in [-1.8, 0.0], panel pass-through [0.0, 1.8],
                             locking split pin [1.8, 5.5] with retention barb at h=4.60..4.75)
    """
    half_l = p.BASE_LEN / 2.0
    c = p.BASE_CHAMFER
    base_ah = Polygon([
        (-half_l + c, -p.BASE_DEPTH),
        (+half_l - c, -p.BASE_DEPTH),
        (+half_l,     -p.BASE_DEPTH + c),
        (+half_l,      0.0),
        (-half_l,      0.0),
        (-half_l,     -p.BASE_DEPTH + c),
    ])
    base_ext = extrude_polygon_z(base_ah, -p.BASE_WID / 2.0, +p.BASE_WID / 2.0)
    v = base_ext.vertices.copy()
    base_local = trimesh.Trimesh(
        vertices=np.column_stack([v[:, 0], v[:, 2], v[:, 1]]),
        faces=base_ext.faces[:, [0, 2, 1]].copy(),
        process=True,
    )
    trimesh.repair.fix_normals(base_local)

    r_shaft = p.PIN_DIA / 2.0
    r_collar = p.PIN_COLLAR_DIA / 2.0
    r_tip = p.PIN_TIP_DIA / 2.0
    pin_profile = [
        (p.PIN_ROOT_FILLET_R, -p.PIN_ROOT_EMBED),
        (p.PIN_ROOT_FILLET_R,  0.00),
        (r_shaft,              p.PIN_ROOT_FILLET_H),
        (r_shaft,              p.PIN_COLLAR_RAMP_START),
        (r_collar,             p.PIN_COLLAR_PEAK_H0),
        (r_collar,             p.PIN_COLLAR_PEAK_H1),
        (r_tip,                p.PIN_HEIGHT),
    ]
    pin_revolved = build_revolved_mesh(pin_profile, segments=p.CYL_SEGMENTS)

    # Trim cylindrical sides flat to u in [-BASE_WID/2, +BASE_WID/2] for support-free flat printing
    slab_h = p.PIN_HEIGHT + p.BASE_DEPTH + 4.0
    slab = trimesh.creation.box(extents=[p.BASE_LEN + 6.0, p.BASE_WID, slab_h])
    slab.apply_translation([0.0, 0.0, 0.5 * (p.PIN_HEIGHT - p.BASE_DEPTH)])
    pin_flat_sided = manifold_intersection(pin_revolved, slab)

    body = manifold_union([base_local, pin_flat_sided])

    # Central flex slot with semicircular stress-relief bottom
    slot_r = p.PIN_SLOT_W / 2.0
    slot_bottom_h = p.PIN_HEIGHT - p.PIN_SLOT_DEPTH
    arc_center_h = slot_bottom_h + slot_r
    slot_top_h = p.PIN_HEIGHT + 1.0

    arc_angles = np.linspace(np.pi, 2.0 * np.pi, p.SLOT_ARC_SEGMENTS, endpoint=True)
    slot_pts = [(slot_r * np.cos(t), arc_center_h + slot_r * np.sin(t)) for t in arc_angles]
    slot_pts.extend([(+slot_r, slot_top_h), (-slot_r, slot_top_h)])
    slot_ext = extrude_polygon_z(Polygon(slot_pts), -p.BASE_WID, +p.BASE_WID)
    sv = slot_ext.vertices.copy()
    slot_cutter = trimesh.Trimesh(
        vertices=np.column_stack([sv[:, 0], sv[:, 2], sv[:, 1]]),
        faces=slot_ext.faces[:, [0, 2, 1]].copy(),
        process=True,
    )
    trimesh.repair.fix_normals(slot_cutter)

    pin_local = manifold_difference(body, [slot_cutter])
    if not (pin_local.is_watertight and pin_local.is_volume):
        raise RuntimeError("Local split-pin column is not watertight.")
    return pin_local


def build_split_pin_columns_x6(pin_local: trimesh.Trimesh) -> trimesh.Trimesh:
    """Lay 6 split-pin columns flat on Z = 0.0 (Z in [0, 4.0 mm]) in a centered 3x2 bed grid."""
    h_mid = 0.5 * (-p.BASE_DEPTH + p.PIN_HEIGHT)
    v = pin_local.vertices.copy()
    # Positive-determinant orientation: (a, u, h) -> (X = a, Y = h_mid - h, Z = u + BASE_WID / 2)
    v_flat = np.column_stack([v[:, 0], h_mid - v[:, 2], v[:, 1] + p.BASE_WID / 2.0])
    single_flat = trimesh.Trimesh(vertices=v_flat, faces=pin_local.faces.copy(), process=True)
    trimesh.repair.fix_normals(single_flat)

    columns = []
    for row in (-0.5, +0.5):
        for col in (-1.0, 0.0, +1.0):
            copy = single_flat.copy()
            copy.apply_translation([col * p.PIN_GRID_DX, row * p.PIN_GRID_DY, 0.0])
            columns.append(copy)
    return manifold_union(columns)


def place_pin_in_assembly(
    pin_local: trimesh.Trimesh, cx: float, cy: float, axis: str
) -> trimesh.Trimesh:
    """Place a single split-pin column in virtual assembly coordinates on the front frame."""
    v = pin_local.vertices.copy()
    a, u, h = v[:, 0], v[:, 1], v[:, 2]
    if axis == "x":
        va = np.column_stack([cx + a, cy - u, -h])
    else:
        va = np.column_stack([cx + u, cy + a, -h])
    mesh = trimesh.Trimesh(vertices=va, faces=pin_local.faces.copy(), process=True)
    trimesh.repair.fix_normals(mesh)
    return mesh


# =============================================================================
# PIECE B — REAR LOCKING PLATE WITH STEPPED SNAP-FIT HOLES & OPTIONAL LOGO INLAY
# =============================================================================
def build_stepped_hole_cutters(cx: float, cy: float) -> list[trimesh.Trimesh]:
    """Build one stepped snap-fit through-hole cutter (Ø 6.25 mm -> Ø 7.00 mm)."""
    cyl_narrow = trimesh.creation.cylinder(
        radius=p.HOLE_NARROW_DIA / 2.0,
        height=p.HOLE_NARROW_H + 1.0,
        sections=p.CYL_SEGMENTS,
    )
    cyl_narrow.apply_translation([cx, cy, 0.5 * (p.HOLE_NARROW_H + 0.1)])

    wide_h = p.REAR_T - p.HOLE_NARROW_H + 0.6
    cyl_wide = trimesh.creation.cylinder(
        radius=p.HOLE_WIDE_DIA / 2.0,
        height=wide_h,
        sections=p.CYL_SEGMENTS,
    )
    cyl_wide.apply_translation([cx, cy, p.HOLE_NARROW_H + 0.5 * wide_h])
    return [cyl_narrow, cyl_wide]


def build_rear_plate_with_holes() -> trimesh.Trimesh:
    """Build plain rear locking plate (206 x 152 x 3.6 mm) with 6 stepped snap-fit holes."""
    rear_poly = rounded_rect_polygon(p.REAR_W, p.REAR_H, p.REAR_R, p.ARC_SEGMENTS)
    rear_solid = extrude_polygon_z(rear_poly, 0.0, p.REAR_T)

    hole_cutters = []
    for _edge, cx, cy, _axis in p.PIN_PLACEMENTS:
        hole_cutters.extend(build_stepped_hole_cutters(cx, cy))
    return manifold_difference(rear_solid, hole_cutters)


def build_logo_inlays(
    rear_plate_plain: trimesh.Trimesh,
    logo_path: Path,
) -> tuple[trimesh.Trimesh, dict[str, trimesh.Trimesh], dict[str, trimesh.Trimesh]]:
    """Subtract a face-down mirrored 2-color logo inlay from the rear plate.

    Returns (rear_plate_with_inlay, rear_inlays_dict, front_reference_inlays_dict).
    """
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

    # Horizontally mirrored (x -> -x) for face-down printing on PEI bed at Z = 0
    prim_mir, sec_mir = orient_two_color_polygons(
        raw_primary,
        raw_secondary,
        target_width_mm=p.LOGO_TARGET_W,
        mirror_x=True,
        simplify_tol_mm=p.LOGO_SIMPLIFY_TOL_MM,
        min_area_mm2=p.LOGO_MIN_POLY_AREA_MM2,
    )
    # Upright (non-mirrored) reference geometry centered in front window
    prim_front, sec_front = orient_two_color_polygons(
        raw_primary,
        raw_secondary,
        target_width_mm=p.LOGO_TARGET_W,
        mirror_x=False,
        simplify_tol_mm=p.LOGO_SIMPLIFY_TOL_MM,
        min_area_mm2=p.LOGO_MIN_POLY_AREA_MM2,
    )

    rear_inlays: dict[str, trimesh.Trimesh] = {}
    front_inlays: dict[str, trimesh.Trimesh] = {}
    cutters: list[trimesh.Trimesh] = []

    for key, poly_mir, poly_front in [
        ("primary", prim_mir, prim_front),
        ("secondary", sec_mir, sec_front),
    ]:
        if isinstance(poly_mir, (Polygon, MultiPolygon)) and not poly_mir.is_empty:
            rear_inlays[f"rear_logo_{key}.stl"] = extrude_polygon_z(
                poly_mir, 0.0, p.LOGO_INLAY_DEPTH
            )
            cutters.append(extrude_polygon_z(poly_mir, -p.CUTTER_Z_EXTRA, p.LOGO_INLAY_DEPTH))
        if isinstance(poly_front, (Polygon, MultiPolygon)) and not poly_front.is_empty:
            front_inlays[f"front_logo_{key}.stl"] = extrude_polygon_z(
                poly_front, 0.0, p.LOGO_INLAY_DEPTH
            )

    rear_plate_final = manifold_difference(rear_plate_plain, cutters)
    return rear_plate_final, rear_inlays, front_inlays


# =============================================================================
# QUICK VALIDATION TEST PIECES
# =============================================================================
def build_single_hole_test_plate() -> trimesh.Trimesh:
    """Build a 32 x 32 x 3.6 mm coupon with one stepped snap-fit hole for fit testing."""
    plate = trimesh.creation.box(extents=[p.TEST_HOLE_PLATE_SIZE, p.TEST_HOLE_PLATE_SIZE, p.REAR_T])
    plate.apply_translation([0.0, 0.0, p.REAR_T / 2.0])
    return manifold_difference(plate, build_stepped_hole_cutters(0.0, 0.0))


def build_fit_check_frame() -> tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """Build lightweight hollow pocket-fit frame and return (with_pockets, solid_before_cut)."""
    outer = rounded_rect_polygon(
        p.TEST_FRAME_OUTER_W, p.TEST_FRAME_OUTER_H, p.TEST_FRAME_OUTER_R, p.ARC_SEGMENTS
    )
    inner = rounded_rect_polygon(
        p.TEST_FRAME_INNER_W, p.TEST_FRAME_INNER_H, p.TEST_FRAME_INNER_R, p.ARC_SEGMENTS
    )
    frame_solid = extrude_polygon_z(outer.difference(inner), 0.0, p.TEST_FRAME_T)
    return manifold_difference(frame_solid, build_pocket_cutters()), frame_solid
