"""Rasterize catalog shapes and match detected blobs against them.

Used by avioweave-terrain: a paint blob found in an aerial image is compared with every catalog item at a few
rotations and scales. If the best soft IoU of the blurred masks (sum of min / sum of max) clears a threshold, the
detection becomes a reference {catalog_id, rotation, scale, score}; otherwise it is kept as an unmatched candidate
and clustered with others (see `describe` / `cluster`) so a person can review a proposed new shape.

Conventions: masks are 2-D arrays with row 0 at the north edge (north-up raster). `rotation_deg` is the compass
bearing of the item's +y axis (0 = north, 90 = east), clockwise.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from .catalog import parse_path

try:
    from scipy import ndimage
except ImportError:  # pragma: no cover - scipy is optional, blur falls back to a box filter
    ndimage = None


def _blur(a, sigma):
    if sigma <= 0:
        return a
    if ndimage is not None:
        return ndimage.gaussian_filter(a, sigma, mode="constant")
    k = max(1, int(round(sigma * 2)))
    out = a.copy()
    for ax in (0, 1):
        c = np.cumsum(np.pad(out, [(k, k) if i == ax else (0, 0) for i in (0, 1)]), axis=ax)
        out = (np.take(c, range(2 * k, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * k), axis=ax)) / (2 * k)
    return out


def item_rings(item, layers=None):
    """All paint rings of an item (optionally only some layer indexes), in meters."""
    rings = []
    for i, L in enumerate(item["layers"]):
        if layers is not None and i not in layers:
            continue
        rings.append(parse_path(L["path"]))
    return rings


def rasterize(item, m_per_px, rotation_deg=0.0, scale=1.0, mirror=False, supersample=4, layers=None,
              size_px=None):
    """Anti-aliased coverage mask (float 0..1) of an item, centered in the returned array."""
    th = math.radians(rotation_deg)
    c, s = math.cos(th), math.sin(th)
    half = 0.5 * scale * math.hypot(*item["size_m"]) / m_per_px + 2
    n = size_px or int(math.ceil(half)) * 2 + 1
    ss = supersample
    acc = np.zeros((n, n), np.float32)
    for layer_rings in item_rings(item, layers):
        img = Image.new("1", (n * ss, n * ss), 0)
        for r in layer_rings:
            pts = []
            for x, y in r:
                x, y = (-x if mirror else x) * scale, y * scale
                e, no = x * c + y * s, -x * s + y * c
                pts.append(((n / 2 + e / m_per_px) * ss, (n / 2 - no / m_per_px) * ss))
            ring_img = Image.new("1", img.size, 0)
            ImageDraw.Draw(ring_img).polygon(pts, fill=1)
            img = Image.fromarray(np.logical_xor(np.array(img), np.array(ring_img)))   # even-odd fill
        a = np.array(img, np.float32).reshape(n, ss, n, ss).mean(axis=(1, 3))
        acc = np.maximum(acc, a)
    return acc


def _center(a, n):
    """Place mask `a` into an n x n canvas with its center of mass at the canvas center."""
    tot = a.sum()
    if tot <= 0:
        return np.zeros((n, n), np.float32)
    ys, xs = np.indices(a.shape)
    cy, cx = (ys * a).sum() / tot, (xs * a).sum() / tot
    out = np.zeros((n, n), np.float32)
    oy, ox = int(round(n / 2 - cy)), int(round(n / 2 - cx))
    y0, x0 = max(0, oy), max(0, ox)
    y1, x1 = min(n, oy + a.shape[0]), min(n, ox + a.shape[1])
    if y1 > y0 and x1 > x0:
        out[y0:y1, x0:x1] = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
    return out


_TPL = {}


def _template(item, m_per_px, bearing, scale, n, blur_px, coverage):
    """What a detector would produce for this item: blurred coverage thresholded to a mask, then blurred like the
    target. Thin strokes (6 in lines at 0.3 m) become about one pixel wide, as they do in the image. Cached."""
    key = (item["id"], round(m_per_px, 4), round(bearing % 360, 1), scale, n, blur_px, coverage)
    t = _TPL.get(key)
    if t is None:
        vis = (_blur(rasterize(item, m_per_px, bearing, scale, layers=[0]), blur_px) > coverage).astype(np.float32)
        t = _blur(_center(vis, n), blur_px)
        if len(_TPL) > 20000:
            _TPL.clear()
        _TPL[key] = t
    return t


_EXT = {}


def _extent(mask, m_per_px):
    """(length, width) in meters along the principal axes of a mask."""
    ys, xs = np.nonzero(mask > 0.5)
    if len(xs) < 3:
        return len(xs) * m_per_px, m_per_px
    e, n = xs - xs.mean(), -(ys - ys.mean())
    w, v = np.linalg.eigh(np.cov(np.vstack([e, n])))
    major = v[:, 1]
    u = e * major[0] + n * major[1]
    t = -e * major[1] + n * major[0]
    return (u.max() - u.min() + 1) * m_per_px, (t.max() - t.min() + 1) * m_per_px


def visible_extent(item, m_per_px, scale, blur_px=0.7, coverage=0.2):
    key = (item["id"], round(m_per_px, 4), scale, blur_px, coverage)
    if key not in _EXT:
        a = _blur(rasterize(item, m_per_px, 0, scale, layers=[0]), blur_px) > coverage
        _EXT[key] = _extent(a, m_per_px)
    return _EXT[key]


def _soft_iou(a, b, shift=1):
    """Best soft IoU (sum of min / sum of max) of two coverage maps over small shifts. Penalizes extra or missing
    paint, unlike a plain correlation, so a compact blob does not match every compact shape. Both maps have empty
    margins (see `_center`), so shifting by slicing equals rolling."""
    if a.sum() == 0 or b.sum() == 0:
        return 0.0
    ys, xs = np.nonzero((a > 1e-3) | (b > 1e-3))
    y0, y1 = max(ys.min() - shift, shift), min(ys.max() + shift + 1, a.shape[0] - shift)
    x0, x1 = max(xs.min() - shift, shift), min(xs.max() + shift + 1, a.shape[1] - shift)
    A = a[y0:y1, x0:x1]
    best = 0.0
    for dy in range(-shift, shift + 1):
        for dx in range(-shift, shift + 1):
            B = b[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
            v = float(np.minimum(A, B).sum()) / float(np.maximum(A, B).sum())
            if v > best:
                best = v
    return best


_VIS = {}


def visible_area(item, m_per_px, scale=1.0, blur_px=0.7, coverage=0.2):
    """Area (m2) of an item's first layer as an aerial detector sees it: blurred coverage above `coverage`."""
    key = (item["id"], round(m_per_px, 4), scale, blur_px, coverage)
    if key not in _VIS:
        a = _blur(rasterize(item, m_per_px, 0, scale, layers=[0]), blur_px)
        _VIS[key] = float((a > coverage).sum()) * m_per_px ** 2
    return _VIS[key]


def principal_bearing(mask):
    """Compass bearing (0..180) of a blob's long axis and its elongation (major/minor std ratio)."""
    ys, xs = np.nonzero(mask > 0.5)
    if len(xs) < 3:
        return 0.0, 1.0
    e, n = xs - xs.mean(), -(ys - ys.mean())
    cov = np.cov(np.vstack([e, n]))
    w, v = np.linalg.eigh(cov)
    major = v[:, 1]
    bearing = math.degrees(math.atan2(major[0], major[1])) % 180
    return bearing, float(math.sqrt(max(w[1], 1e-9) / max(w[0], 1e-9)))


def match(mask, m_per_px, catalog, candidates=None, bearing_hint=None, scales=(0.67, 0.8, 1.0, 1.25),
          blur_px=0.7, min_score=0.65, min_margin=0.04, area_tolerance=(0.5, 2.0), visible_coverage=0.2):
    """Best catalog matches for one detected blob.

    mask: 2-D array (bool or coverage) cropped around one detection. bearing_hint: road/lane bearing in degrees
    (arrows and words then only try that direction, its reverse, and +-10 degrees). Returns a list of dicts sorted by
    score: {catalog_id, rotation_deg, scale, mirror, score, margin, matched}. `margin` is the lead over the next
    different item; `matched` needs score >= min_score AND margin >= min_margin (an ambiguous blob stays unmatched
    and goes to clustering instead of being forced onto the nearest shape).
    """
    m = np.asarray(mask, np.float32)
    area_m2 = float(m.sum()) * m_per_px ** 2
    blob_len, blob_wid = _extent(m, m_per_px)
    if bearing_hint is not None:
        bearing_hint = round(bearing_hint / 2.5) * 2.5          # lets templates be reused across blobs
    items = [catalog["_by_id"][c] for c in candidates] if candidates else catalog["items"]
    n = int(max(m.shape) * 1.5) + 8
    for it in items:
        n = max(n, int(math.hypot(*it["size_m"]) * max(scales) / m_per_px) + 8)
    n += n % 2 == 0
    target = _blur(_center(m, n), blur_px)
    out = []
    for it in items:
        sym = it.get("symmetry", 1)          # rotational symmetry order: 1, 2, 4 or 0 (round)
        span = 360 / sym if sym else 10
        if bearing_hint is None:
            bearings = [b for b in range(0, 360, 10) if b < span]
        else:
            bearings = sorted({round((bearing_hint + o + f) % span, 1) for f in (0, 180) for o in (-10, -5, 0, 5, 10)})
        best = None
        for sc in scales:
            # Compare with the area a detector would SEE: thin strokes (6 in lines at 0.3 m) blur to about a pixel
            # wide, so the visible area is much larger than the painted area.
            vis = visible_area(it, m_per_px, sc, blur_px, visible_coverage)
            ratio = area_m2 / max(vis, 1e-6)
            if not area_tolerance[0] <= ratio <= area_tolerance[1]:
                continue
            il, iw = visible_extent(it, m_per_px, sc, blur_px, visible_coverage)
            if not (0.65 <= blob_len / max(il, 1e-6) <= 1.5 and 0.5 <= blob_wid / max(iw, 1e-6) <= 2.0):
                continue                                            # wrong proportions: skip the render
            for b in bearings:
                tpl = _template(it, m_per_px, b, sc, n, blur_px, visible_coverage)
                v = _soft_iou(target, tpl)
                if best is None or v > best["score"]:
                    best = {"catalog_id": it["id"], "rotation_deg": round(b % 360, 1), "scale": sc, "mirror": False,
                            "score": round(v, 3)}
        if best is not None and bearing_hint is None:
            b0 = best["rotation_deg"]
            for b in (b0 - 5, b0 - 2.5, b0 + 2.5, b0 + 5):
                tpl = _template(it, m_per_px, b, best["scale"], n, blur_px, visible_coverage)
                v = _soft_iou(target, tpl)
                if v > best["score"]:
                    best.update(rotation_deg=round(b % 360, 1), score=round(v, 3))
        if best is not None:
            out.append(best)
    out.sort(key=lambda r: -r["score"])
    for i, r in enumerate(out):
        nxt = out[i + 1]["score"] if i + 1 < len(out) else 0.0
        r["margin"] = round(r["score"] - nxt, 3) if i == 0 else 0.0
        r["matched"] = i == 0 and r["score"] >= min_score and r["margin"] >= min_margin
    return out


def describe(mask, m_per_px, grid=24):
    """Rotation-normalized shape descriptor of an unmatched blob: long axis vertical, fitted into grid x grid."""
    m = np.asarray(mask, np.float32)
    bearing, elong = principal_bearing(m)
    ys, xs = np.nonzero(m > 0.5)
    if len(xs) == 0:
        return None
    # rotate so the long axis points up (bearing 0)
    img = Image.fromarray((m * 255).astype(np.uint8)).rotate(bearing, resample=Image.Resampling.BILINEAR, expand=True)
    a = np.array(img, np.float32) / 255
    ys, xs = np.nonzero(a > 0.5)
    if len(xs) == 0:
        return None
    crop = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = crop.shape
    side = max(h, w)
    sq = np.zeros((side, side), np.float32)
    sq[(side - h) // 2:(side - h) // 2 + h, (side - w) // 2:(side - w) // 2 + w] = crop
    small = np.array(Image.fromarray((sq * 255).astype(np.uint8)).resize((grid, grid), Image.Resampling.BILINEAR),
                     np.float32) / 255
    return {"grid": small, "length_m": h * m_per_px, "width_m": w * m_per_px, "bearing": bearing,
            "elongation": elong, "area_m2": float(m.sum()) * m_per_px ** 2}


def _desc_sim(a, b):
    best = 0.0
    for g in (b["grid"], b["grid"][::-1, ::-1], b["grid"][:, ::-1], b["grid"][::-1, :]):
        v = float((a["grid"] * g).sum()) / math.sqrt(float((a["grid"] ** 2).sum() * (g ** 2).sum()) or 1)
        best = max(best, v)
    return best


def cluster(descs, min_sim=0.85, max_size_ratio=1.35):
    """Greedy leader clustering of descriptors (dicts from `describe`). Returns lists of indexes, biggest first."""
    leaders, groups = [], []
    order = sorted(range(len(descs)), key=lambda i: -descs[i]["area_m2"])
    for i in order:
        d = descs[i]
        placed = False
        for k, L in enumerate(leaders):
            r = max(d["length_m"], 1e-3) / max(L["length_m"], 1e-3)
            if 1 / max_size_ratio <= r <= max_size_ratio and _desc_sim(d, L) >= min_sim:
                groups[k].append(i)
                placed = True
                break
        if not placed:
            leaders.append(d)
            groups.append([i])
    return sorted(groups, key=len, reverse=True)
