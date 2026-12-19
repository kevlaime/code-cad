"""2D raster logo segmentation and sub-pixel vectorization helpers (units: mm)."""

from __future__ import annotations

from pathlib import Path

import contourpy
import numpy as np
from PIL import Image
from scipy import ndimage
from shapely.affinity import scale as shp_scale, translate as shp_translate
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union


def _ensure_multipolygon(geom, min_area: float = 0.0) -> MultiPolygon:
    if geom is None or geom.is_empty:
        return MultiPolygon()
    if isinstance(geom, Polygon):
        polys = [geom]
    else:
        polys = [p for p in getattr(geom, "geoms", []) if isinstance(p, Polygon)]
    return MultiPolygon([p for p in polys if (not p.is_empty and p.area >= min_area)])


def segment_two_color_png(
    image_path: Path,
    white_bg_threshold: float = 240.0,
    blue_chroma_min: float = 25.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Segment a two-color RGBA PNG into (primary_alpha, secondary_alpha) fields in [0, 1].

    Uses connected-component classification so anti-aliased outlines and shadows stay
    assigned to their parent shape, then extends ownership to boundary anti-aliased
    pixels via Euclidean distance transform.
    """
    arr = np.array(Image.open(image_path).convert("RGBA"))
    r = arr[:, :, 0].astype(np.float64)
    g = arr[:, :, 1].astype(np.float64)
    b = arr[:, :, 2].astype(np.float64)
    a = arr[:, :, 3].astype(np.float64)

    is_white_bg = (r > white_bg_threshold) & (g > white_bg_threshold) & (b > white_bg_threshold)
    alpha = np.where(is_white_bg, 0.0, a) / 255.0

    fg_core = alpha >= 0.45
    labels, n_comp = ndimage.label(fg_core, structure=np.ones((3, 3), dtype=int))

    # Primary color: chromatic/blue-dominant seed; secondary color: neutral/gray seed
    is_primary_seed = fg_core & ((b - r) > blue_chroma_min)
    is_secondary_seed = fg_core & ((b - r) <= blue_chroma_min) & (r > 70.0)

    primary_core = np.zeros_like(fg_core, dtype=bool)
    secondary_core = np.zeros_like(fg_core, dtype=bool)

    for cid in range(1, n_comp + 1):
        comp = labels == cid
        if int(comp.sum()) < 5:
            continue
        if int((comp & is_primary_seed).sum()) >= int((comp & is_secondary_seed).sum()):
            primary_core |= comp
        else:
            secondary_core |= comp

    dist_primary = ndimage.distance_transform_edt(~primary_core)
    dist_secondary = ndimage.distance_transform_edt(~secondary_core)
    owner_primary = dist_primary <= dist_secondary

    alpha_primary = np.where(owner_primary & (dist_primary <= 2.5), alpha, 0.0)
    alpha_secondary = np.where((~owner_primary) & (dist_secondary <= 2.5), alpha, 0.0)

    ys, xs = np.where(alpha > 0.05)
    if len(ys) == 0:
        raise ValueError(f"No foreground pixels found in {image_path}")
    pad = 8
    y0 = max(0, int(ys.min()) - pad)
    y1 = min(alpha.shape[0], int(ys.max()) + pad + 1)
    x0 = max(0, int(xs.min()) - pad)
    x1 = min(alpha.shape[1], int(xs.max()) + pad + 1)
    return alpha_primary[y0:y1, x0:x1], alpha_secondary[y0:y1, x0:x1]


def alpha_field_to_multipolygon(
    field: np.ndarray,
    level: float = 0.5,
    smooth_sigma: float = 0.55,
    upsample_factor: int = 4,
    min_area_px: float = 1.0,
) -> MultiPolygon:
    """Vectorize an anti-aliased [0, 1] alpha field via sub-pixel marching squares."""
    if np.max(field) < level:
        return MultiPolygon()

    pad = 4
    padded = np.pad(field, pad_width=pad, mode="constant", constant_values=0.0)
    work = ndimage.gaussian_filter(padded, sigma=smooth_sigma) if smooth_sigma > 0 else padded
    if upsample_factor > 1:
        hi = ndimage.zoom(work, zoom=upsample_factor, order=3)
    else:
        hi = work

    h_hi, w_hi = hi.shape
    xs = np.linspace(-float(pad), float(padded.shape[1] - pad - 1), w_hi)
    ys = np.linspace(-float(pad), float(padded.shape[0] - pad - 1), h_hi)

    cgen = contourpy.contour_generator(
        x=xs, y=ys, z=hi, fill_type=contourpy.FillType.ChunkCombinedOffsetOffset
    )
    pts_chunks, line_off_chunks, outer_off_chunks = cgen.filled(level, 2.0)

    polys = []
    for pts, line_offs, outer_offs in zip(pts_chunks, line_off_chunks, outer_off_chunks):
        if pts is None or len(pts) == 0:
            continue
        for k in range(len(outer_offs) - 1):
            rings = []
            for r_idx in range(outer_offs[k], outer_offs[k + 1]):
                ring = pts[line_offs[r_idx] : line_offs[r_idx + 1]]
                if len(ring) >= 3:
                    rings.append(ring)
            if not rings:
                continue
            poly = Polygon(rings[0], rings[1:] if len(rings) > 1 else None)
            if not poly.is_valid:
                poly = poly.buffer(0)
            if not poly.is_empty and poly.area >= min_area_px:
                polys.append(poly)

    if not polys:
        return MultiPolygon()
    return _ensure_multipolygon(unary_union(polys))


def orient_two_color_polygons(
    raw_primary: MultiPolygon,
    raw_secondary: MultiPolygon,
    target_width_mm: float,
    mirror_x: bool = True,
    simplify_tol_mm: float = 0.025,
    min_area_mm2: float = 0.02,
) -> tuple[MultiPolygon, MultiPolygon]:
    """Scale, center at (0, 0), optionally mirror along X, and enforce exact 2D separation.

    Coordinate transform from image pixels (col right, row down) to CAD (mm):
      - Normal upright view:  x = +(col - cx) * s, y = -(row - cy) * s
      - Face-down PEI inlay (mirror_x=True):
          x = -(col - cx) * s, y = -(row - cy) * s
        When the printed part is flipped (viewing Z = 0 from -Z), x_view = -x reads upright.
    """
    combined = unary_union([raw_primary, raw_secondary])
    if combined.is_empty:
        raise ValueError("Both color polygons are empty.")
    minx, miny, maxx, maxy = combined.bounds
    cx = 0.5 * (minx + maxx)
    cy = 0.5 * (miny + maxy)
    scale_mm = target_width_mm / (maxx - minx)
    sx = -scale_mm if mirror_x else scale_mm
    sy = -scale_mm

    def _transform(geom: MultiPolygon) -> MultiPolygon:
        if geom.is_empty:
            return MultiPolygon()
        g = shp_translate(geom, xoff=-cx, yoff=-cy)
        g = shp_scale(g, xfact=sx, yfact=sy, origin=(0.0, 0.0))
        if simplify_tol_mm > 0:
            g = g.simplify(simplify_tol_mm, preserve_topology=True)
        g = g.buffer(0)
        return _ensure_multipolygon(g, min_area=min_area_mm2)

    primary_mm = _transform(raw_primary)
    secondary_mm = _transform(raw_secondary)
    if not secondary_mm.is_empty and not primary_mm.is_empty:
        secondary_mm = _ensure_multipolygon(
            secondary_mm.difference(primary_mm).buffer(0), min_area=min_area_mm2
        )
    return primary_mm, secondary_mm
