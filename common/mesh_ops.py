"""Reusable trimesh, manifold3d, and Shapely geometry helpers (units: mm)."""

from __future__ import annotations

import manifold3d
import numpy as np
import trimesh
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.polygon import orient


def trimesh_to_manifold(mesh: trimesh.Trimesh) -> manifold3d.Manifold:
    """Convert a closed Trimesh into a manifold3d.Manifold solid."""
    m_data = manifold3d.Mesh(
        vert_properties=np.ascontiguousarray(mesh.vertices, dtype=np.float32),
        tri_verts=np.ascontiguousarray(mesh.faces, dtype=np.uint32),
    )
    mf = manifold3d.Manifold(m_data)
    if mf.status() != manifold3d.Error.NoError:
        raise RuntimeError(f"Failed to convert Trimesh to Manifold: {mf.status()}")
    return mf


def manifold_to_trimesh(mf: manifold3d.Manifold) -> trimesh.Trimesh:
    """Convert a manifold3d.Manifold solid back into a repaired Trimesh."""
    m_data = mf.to_mesh()
    verts = np.asarray(m_data.vert_properties[:, :3], dtype=np.float64)
    faces = np.asarray(m_data.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=True)
    trimesh.repair.fix_normals(tm)
    return tm


def manifold_union(meshes: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    """Exact boolean union of one or more Trimesh solids."""
    if not meshes:
        raise ValueError("manifold_union requires at least one mesh.")
    if len(meshes) == 1:
        return meshes[0].copy()
    mfs = [trimesh_to_manifold(m) for m in meshes]
    res = manifold3d.Manifold.batch_boolean(mfs, manifold3d.OpType.Add)
    return manifold_to_trimesh(res)


def manifold_difference(base: trimesh.Trimesh, cutters: list[trimesh.Trimesh]) -> trimesh.Trimesh:
    """Exact boolean subtraction of one or more cutter solids from a base solid."""
    if not cutters:
        return base.copy()
    mf_base = trimesh_to_manifold(base)
    mf_cut = manifold3d.Manifold.batch_boolean(
        [trimesh_to_manifold(c) for c in cutters], manifold3d.OpType.Add
    )
    return manifold_to_trimesh(mf_base - mf_cut)


def manifold_intersection(a: trimesh.Trimesh, b: trimesh.Trimesh) -> trimesh.Trimesh:
    """Exact boolean intersection of two Trimesh solids."""
    return manifold_to_trimesh(trimesh_to_manifold(a) ^ trimesh_to_manifold(b))


def manifold_intersection_volume(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float:
    """Return the exact 3D overlap volume (mm^3) between two Trimesh solids."""
    return float((trimesh_to_manifold(a) ^ trimesh_to_manifold(b)).volume())


def shapely_to_cross_section(geom: Polygon | MultiPolygon) -> manifold3d.CrossSection:
    """Convert a Shapely Polygon/MultiPolygon into a manifold3d.CrossSection (CCW outer / CW holes)."""
    geoms = [geom] if geom.geom_type == "Polygon" else list(geom.geoms)
    rings = []
    for poly in geoms:
        if poly.is_empty or poly.area < 1e-5:
            continue
        p_orient = orient(poly, sign=1.0)
        ext = np.asarray(p_orient.exterior.coords[:-1], dtype=np.float64)
        if len(ext) >= 3:
            rings.append(ext)
        for hole in p_orient.interiors:
            h_coords = np.asarray(hole.coords[:-1], dtype=np.float64)
            if len(h_coords) >= 3:
                rings.append(h_coords)
    return manifold3d.CrossSection(rings)


def rounded_rect_polygon(
    width: float,
    height: float,
    radius: float,
    arc_segments: int = 32,
) -> Polygon:
    """Create a CCW rounded-rectangle Polygon centered at (0, 0)."""
    hw = width / 2.0
    hh = height / 2.0
    r = max(radius, 0.01)
    corners = [
        (hw - r, hh - r, 0.0, np.pi / 2.0),
        (-hw + r, hh - r, np.pi / 2.0, np.pi),
        (-hw + r, -hh + r, np.pi, 3.0 * np.pi / 2.0),
        (hw - r, -hh + r, 3.0 * np.pi / 2.0, 2.0 * np.pi),
    ]
    pts = []
    for cx, cy, a0, a1 in corners:
        for a in np.linspace(a0, a1, arc_segments, endpoint=False):
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return Polygon(pts)


def extrude_polygon_z(poly: Polygon | MultiPolygon, z0: float, z1: float) -> trimesh.Trimesh:
    """Extrude a Shapely Polygon or MultiPolygon along Z in [z0, z1] into a closed Trimesh."""
    height = z1 - z0
    geoms = [poly] if isinstance(poly, Polygon) else list(poly.geoms)
    meshes = []
    for g in geoms:
        if g.is_empty or g.area < 1e-4:
            continue
        m = trimesh.creation.extrude_polygon(g, height=height)
        if z0 != 0.0:
            m.apply_translation([0.0, 0.0, z0])
        trimesh.repair.fix_normals(m)
        meshes.append(m)
    if not meshes:
        raise ValueError("No valid polygons found to extrude.")
    return meshes[0] if len(meshes) == 1 else manifold_union(meshes)


def build_revolved_mesh(profile_rz: list[tuple[float, float]], segments: int = 64) -> trimesh.Trimesh:
    """Build a closed solid of revolution around Z from an ordered (r, z) polyline (r > 0)."""
    angles = np.linspace(0.0, 2.0 * np.pi, segments, endpoint=False)
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)

    rings = [
        np.column_stack([r * cos_a, r * sin_a, np.full(segments, z, dtype=np.float64)])
        for r, z in profile_rz
    ]
    n_rings = len(rings)
    center_bot = np.array([[0.0, 0.0, profile_rz[0][1]]], dtype=np.float64)
    center_top = np.array([[0.0, 0.0, profile_rz[-1][1]]], dtype=np.float64)
    vertices = np.vstack(rings + [center_bot, center_top])

    idx_cbot = n_rings * segments
    idx_ctop = n_rings * segments + 1

    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces.append([idx_cbot, j, i])
        for k in range(n_rings - 1):
            r0 = k * segments
            r1 = (k + 1) * segments
            faces.append([r0 + i, r0 + j, r1 + j])
            faces.append([r0 + i, r1 + j, r1 + i])
        rtop = (n_rings - 1) * segments
        faces.append([idx_ctop, rtop + i, rtop + j])

    mesh = trimesh.Trimesh(vertices=vertices, faces=np.array(faces, dtype=np.int64), process=True)
    trimesh.repair.fix_normals(mesh)
    if not (mesh.is_watertight and mesh.is_volume):
        raise RuntimeError("Revolved solid is not watertight or valid volume.")
    return mesh
