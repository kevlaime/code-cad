"""CLI build and automated verification script for the SMS 51 mm sanitary pipe cap.

Usage (from repository root):
    python parts/sms-51-cap/src/build.py --base-stl path/to/sms51_base.stl
    python parts/sms-51-cap/src/build.py --base-stl path/to/sms51_base.stl --logo path/to/logo.png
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

from common.checks import verify_mesh_solid, verify_no_overlap, verify_volume_conservation
import model as m


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Prepare an SMS 51 mm cap with an optional face-down multicolor CFS logo inlay."
    )
    parser.add_argument(
        "--base-stl",
        type=Path,
        required=True,
        help="Path to the input SMS 51 mm cap STL mesh.",
    )
    parser.add_argument(
        "--logo",
        type=Path,
        default=None,
        help="Optional path to a 2-color RGBA PNG logo for face-down CFS inlay.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=PART_DIR / "dist",
        help="Output directory for generated meshes (default: parts/sms-51-cap/dist).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.base_stl.exists():
        raise FileNotFoundError(f"Base STL not found: {args.base_stl}")
    if args.logo is not None and not args.logo.exists():
        raise FileNotFoundError(f"Logo file not found: {args.logo}")

    dist_dir: Path = args.out_dir
    dist_dir.mkdir(parents=True, exist_ok=True)

    print("=== BUILDING SMS 51 mm CAP ===")
    cap_base, inlays, orig_vol = m.build_cap_with_optional_logo(args.base_stl, args.logo)

    outputs = {"sms51_cap_base.stl": cap_base, **inlays}
    for fname, mesh in outputs.items():
        mesh.export(dist_dir / fname)
        verify_mesh_solid(fname, mesh, require_z_zero=True)

    if inlays:
        print("\n=== MULTICOLOR OVERLAP & VOLUME CONSERVATION CHECKS ===")
        inlay_items = list(inlays.items())
        pairs = [("sms51_cap_base.stl vs " + name, cap_base, mesh) for name, mesh in inlay_items]
        for i in range(len(inlay_items)):
            for j in range(i + 1, len(inlay_items)):
                pairs.append(
                    (f"{inlay_items[i][0]} vs {inlay_items[j][0]}", inlay_items[i][1], inlay_items[j][1])
                )
        verify_no_overlap(pairs)
        verify_volume_conservation(
            "SMS 51 mm cap + logo inlays",
            cap_base,
            list(inlays.values()),
            orig_vol,
        )

    print(f"\n[OK] SMS 51 mm cap built, verified, and exported to: {dist_dir}")


if __name__ == "__main__":
    main()
