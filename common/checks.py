"""Mandatory automated geometric validations (AGENTS.md Section 7)."""

from __future__ import annotations

import trimesh

from common.mesh_ops import manifold_intersection_volume


def verify_mesh_solid(
    name: str,
    mesh: trimesh.Trimesh,
    require_z_zero: bool = True,
    z_tol: float = 1e-3,
) -> None:
    """Report mesh stats and raise RuntimeError if integrity or placement checks fail."""
    bmin, bmax = mesh.bounds
    dims = bmax - bmin
    print(f"\n[{name}]")
    print(f"  X : [{bmin[0]:8.3f}, {bmax[0]:8.3f}] mm  (width  = {dims[0]:7.3f} mm)")
    print(f"  Y : [{bmin[1]:8.3f}, {bmax[1]:8.3f}] mm  (height = {dims[1]:7.3f} mm)")
    print(f"  Z : [{bmin[2]:8.3f}, {bmax[2]:8.3f}] mm  (depth  = {dims[2]:7.3f} mm)")
    print(f"  Faces / Vertices : {len(mesh.faces):,} / {len(mesh.vertices):,}")
    print(f"  Volume           : {mesh.volume:,.2f} mm^3 ({mesh.volume / 1000.0:.2f} cm^3)")
    print(
        f"  is_watertight={mesh.is_watertight} | "
        f"is_volume={mesh.is_volume} | "
        f"winding_ok={mesh.is_winding_consistent}"
    )

    if not mesh.is_watertight:
        raise RuntimeError(f"[{name}] Mesh is not watertight.")
    if not mesh.is_volume:
        raise RuntimeError(f"[{name}] Mesh is not a valid closed volume.")
    if not mesh.is_winding_consistent:
        raise RuntimeError(f"[{name}] Mesh has inconsistent face winding / normals.")
    if mesh.volume <= 0.0:
        raise RuntimeError(f"[{name}] Mesh volume must be positive (got {mesh.volume}).")
    if require_z_zero and abs(float(bmin[2])) >= z_tol:
        raise RuntimeError(
            f"[{name}] Bottom face is not resting on Z=0.000 (Z_min={bmin[2]:.4f} mm)."
        )


def verify_no_overlap(
    pairs: list[tuple[str, trimesh.Trimesh, trimesh.Trimesh]],
    max_overlap_mm3: float = 1e-4,
) -> None:
    """Verify pairwise boolean intersection volume is below threshold for all pairs."""
    for label, mesh_a, mesh_b in pairs:
        vol = manifold_intersection_volume(mesh_a, mesh_b)
        print(f"  {label:44s} : {vol:.6f} mm^3")
        if vol >= max_overlap_mm3:
            raise RuntimeError(
                f"Overlap detected for '{label}': {vol:.6f} mm^3 (limit {max_overlap_mm3} mm^3)."
            )


def verify_volume_conservation(
    label: str,
    base_final: trimesh.Trimesh,
    inlays: list[trimesh.Trimesh],
    base_original_volume: float,
    tol_mm3: float = 1e-2,
) -> None:
    """Verify vol(base_final) + sum(vol(inlays)) == vol(base_original) within tol_mm3."""
    combined_vol = float(base_final.volume) + sum(float(m.volume) for m in inlays)
    diff = abs(combined_vol - float(base_original_volume))
    print(
        f"  {label:44s} : orig={base_original_volume:.2f} | "
        f"parts={combined_vol:.2f} | diff={diff:.6f} mm^3"
    )
    if diff >= tol_mm3:
        raise RuntimeError(
            f"Volume conservation failed for '{label}': diff={diff:.6f} mm^3 (limit {tol_mm3} mm^3)."
        )
