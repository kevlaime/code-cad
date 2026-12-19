"""CLI build and automated verification script for the HMI cutout cover.

Usage (from repository root):
    python parts/hmi-cutout-cover/src/build.py
    python parts/hmi-cutout-cover/src/build.py --logo path/to/logo.png
    python parts/hmi-cutout-cover/src/build.py --tests-only
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PART_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = PART_DIR.parent.parent
for _p in (str(REPO_ROOT), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import numpy as np
import trimesh

from common.checks import verify_mesh_solid, verify_no_overlap, verify_volume_conservation
from common.mesh_ops import manifold_union
import model as m
import params as p


def flip_rear_for_assembly(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """Rotate 180 deg around Y (X -> -X, Z -> -Z) and seat behind PANEL_SHEET_T."""
    v = mesh.vertices.copy()
    flipped = trimesh.Trimesh(
        vertices=np.column_stack([-v[:, 0], v[:, 1], -p.PANEL_SHEET_T - v[:, 2]]),
        faces=mesh.faces.copy(),
        process=True,
    )
    trimesh.repair.fix_normals(flipped)
    return flipped


def run_validation_coupons(dist_dir: Path, pin_local: trimesh.Trimesh) -> None:
    print("\n=== BUILDING QUICK VALIDATION COUPONS ===")
    test_hole = m.build_single_hole_test_plate()
    test_frame, test_frame_solid = m.build_fit_check_frame()

    for fname, mesh in [
        ("test_single_hole.stl", test_hole),
        ("test_fit_frame.stl", test_frame),
    ]:
        mesh.export(dist_dir / fname)
        verify_mesh_solid(fname, mesh, require_z_zero=True)

    print("\n=== VERIFYING VALIDATION COUPONS IN VIRTUAL ASSEMBLY ===")
    pin_center = m.place_pin_in_assembly(pin_local, 0.0, 0.0, "x")
    assembled_pins = manifold_union(
        [m.place_pin_in_assembly(pin_local, cx, cy, axis) for _e, cx, cy, axis in p.PIN_PLACEMENTS]
    )
    verify_no_overlap([
        ("1 split-pin vs test_single_hole (locked)", pin_center, flip_rear_for_assembly(test_hole)),
        ("6 split-pins vs test_fit_frame", assembled_pins, test_frame),
    ])

    expected_pockets_vol = len(p.PIN_PLACEMENTS) * p.POCKET_LEN * p.POCKET_WID * p.POCKET_DEPTH
    actual_pockets_vol = float(test_frame_solid.volume - test_frame.volume)
    pockets_diff = abs(actual_pockets_vol - expected_pockets_vol)
    print(
        f"  6 pockets volume (actual vs theoretical)     : "
        f"{actual_pockets_vol:.3f} vs {expected_pockets_vol:.3f} mm^3 (diff={pockets_diff:.6f} mm^3)"
    )
    if pockets_diff >= 1e-2:
        raise RuntimeError(f"Pocket volume mismatch: diff={pockets_diff:.6f} mm^3")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build parametric 2-piece HMI cutout cover.")
    parser.add_argument(
        "--logo",
        type=Path,
        default=None,
        help="Optional path to a 2-color RGBA PNG logo for face-down CFS inlay.",
    )
    parser.add_argument(
        "--tests-only",
        action="store_true",
        help="Generate and verify only the quick fit-check test coupons.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=PART_DIR / "dist",
        help="Output directory for generated meshes (default: parts/hmi-cutout-cover/dist).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dist_dir: Path = args.out_dir
    dist_dir.mkdir(parents=True, exist_ok=True)

    pin_local = m.build_single_split_pin_column_local()
    if args.tests_only:
        run_validation_coupons(dist_dir, pin_local)
        print("\n[OK] Validation coupons built and verified.")
        return

    print("=== BUILDING PIECE A: FRONT FRAME + MOLDING + 6 SPLIT-PIN COLUMNS ===")
    front_base = m.build_front_frame_base()
    front_molding = m.build_half_cylinder_molding()
    pins_x6 = m.build_split_pin_columns_x6(pin_local)

    print("\n=== BUILDING PIECE B: REAR LOCKING PLATE ===")
    rear_plain = m.build_rear_plate_with_holes()
    rear_inlays: dict[str, trimesh.Trimesh] = {}
    front_inlays: dict[str, trimesh.Trimesh] = {}

    if args.logo is not None:
        if not args.logo.exists():
            raise FileNotFoundError(f"Logo file not found: {args.logo}")
        print(f"Embedding optional 2-color logo inlay from: {args.logo}")
        rear_plate, rear_inlays, front_inlays = m.build_logo_inlays(rear_plain, args.logo)
    else:
        print("No --logo provided: building plain (unbranded) rear plate.")
        rear_plate = rear_plain

    # Export and validate all bodies
    bed_resting_outputs: dict[str, trimesh.Trimesh] = {
        "front_frame_base.stl": front_base,
        "split_pin_columns_x6.stl": pins_x6,
        "rear_plate.stl": rear_plate,
        **rear_inlays,
        **front_inlays,
    }
    for fname, mesh in bed_resting_outputs.items():
        mesh.export(dist_dir / fname)
        verify_mesh_solid(fname, mesh, require_z_zero=True)

    front_molding.export(dist_dir / "front_frame_molding.stl")
    verify_mesh_solid("front_frame_molding.stl", front_molding, require_z_zero=False)
    molding_z_min = float(front_molding.bounds[0, 2])
    if abs(molding_z_min - p.FRAME_T) >= 1e-3:
        raise RuntimeError(
            f"front_frame_molding.stl Z_min={molding_z_min:.4f} mm, expected {p.FRAME_T:.4f} mm."
        )

    # Multi-part overlap & volume conservation checks
    print("\n=== MULTI-PART & MULTICOLOR OVERLAP CHECKS ===")
    overlap_pairs: list[tuple[str, trimesh.Trimesh, trimesh.Trimesh]] = [
        ("front_frame_base vs front_frame_molding", front_base, front_molding),
    ]
    rear_items = list(rear_inlays.items())
    for name, inlay in rear_items:
        overlap_pairs.append((f"rear_plate vs {name}", rear_plate, inlay))
    for i in range(len(rear_items)):
        for j in range(i + 1, len(rear_items)):
            overlap_pairs.append(
                (f"{rear_items[i][0]} vs {rear_items[j][0]}", rear_items[i][1], rear_items[j][1])
            )

    front_items = list(front_inlays.items())
    for name, inlay in front_items:
        overlap_pairs.append((f"front_frame_base vs {name}", front_base, inlay))
    for i in range(len(front_items)):
        for j in range(i + 1, len(front_items)):
            overlap_pairs.append(
                (f"{front_items[i][0]} vs {front_items[j][0]}", front_items[i][1], front_items[j][1])
            )

    verify_no_overlap(overlap_pairs)
    if rear_inlays:
        verify_volume_conservation(
            "Piece B rear plate + inlays",
            rear_plate,
            list(rear_inlays.values()),
            float(rear_plain.volume),
        )

    # Virtual sandwich assembly verification
    print("\n=== VIRTUAL SANDWICH ASSEMBLY VERIFICATION (1.8 mm SHEET) ===")
    assembled_pins = manifold_union(
        [m.place_pin_in_assembly(pin_local, cx, cy, axis) for _e, cx, cy, axis in p.PIN_PLACEMENTS]
    )
    pmin, pmax = assembled_pins.bounds
    pdims = pmax - pmin
    print(
        f"  Assembled 6-pin outer envelope               : "
        f"{pdims[0]:.3f} x {pdims[1]:.3f} mm (max {p.PIN_ENVELOPE_W:.1f} x {p.PIN_ENVELOPE_H:.1f} mm)"
    )
    if pdims[0] > p.PIN_ENVELOPE_W + 1e-3 or pdims[1] > p.PIN_ENVELOPE_H + 1e-3:
        raise RuntimeError("Assembled split-pin envelope exceeds panel cutout allowance.")

    verify_no_overlap([
        ("6 split-pins vs front_frame_base", assembled_pins, front_base),
        ("6 split-pins vs rear_plate (locked)", assembled_pins, flip_rear_for_assembly(rear_plate)),
    ])

    run_validation_coupons(dist_dir, pin_local)
    print(f"\n[OK] All meshes built, verified, and exported to: {dist_dir}")


if __name__ == "__main__":
    main()
