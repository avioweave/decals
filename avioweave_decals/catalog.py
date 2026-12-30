"""Load and validate catalog/catalog.json (no third-party dependencies)."""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PATH = os.path.join(os.path.dirname(HERE), "catalog", "catalog.json")

CATEGORIES = {"marking", "parking", "airport", "utility"}
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PATH_RE = re.compile(r"^(M-?[0-9.]+ -?[0-9.]+( L-?[0-9.]+ -?[0-9.]+)+ Z ?)+$")


def parse_path(d):
    """SVG path (M/L/Z only) -> list of rings, each a list of (x, y) floats in meters."""
    rings = []
    for part in d.split("Z"):
        part = part.strip()
        if not part:
            continue
        nums = [float(v) for v in re.findall(r"-?[0-9.]+(?:e-?[0-9]+)?", part)]
        rings.append(list(zip(nums[0::2], nums[1::2])))
    return rings


def ring_area(r):
    return 0.5 * sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:] + r[:1]))


def validate(cat):
    """Return a list of problems (empty = valid). Mirrors catalog/schema.json and src/validate.js."""
    errs = []
    for key in ("catalog", "version", "units", "colors", "materials", "line_styles", "items"):
        if key not in cat:
            errs.append(f"missing top-level key {key}")
    if errs:
        return errs
    if cat["units"] != "meters":
        errs.append("units must be meters")
    seen = set()
    for it in cat["items"]:
        iid = it.get("id", "?")
        if not ID_RE.match(str(iid)):
            errs.append(f"{iid}: bad id")
        if iid in seen:
            errs.append(f"{iid}: duplicate id")
        seen.add(iid)
        for k in ("name", "category", "size_m", "source", "default_color", "material", "layers", "approximate"):
            if k not in it:
                errs.append(f"{iid}: missing {k}")
        if it.get("category") not in CATEGORIES:
            errs.append(f"{iid}: unknown category {it.get('category')}")
        src = it.get("source", {})
        if not src.get("document") or not src.get("where"):
            errs.append(f"{iid}: source needs document and where")
        if not src.get("url") and not it.get("approximate"):
            errs.append(f"{iid}: a non-approximate item needs a source url")
        w, h = it.get("size_m", [0, 0])
        if not (0.05 <= w <= 20 and 0.05 <= h <= 20):
            errs.append(f"{iid}: size_m out of range {w}x{h}")
        if not it.get("layers"):
            errs.append(f"{iid}: no layers")
        for L in it.get("layers", []):
            if L.get("color") not in cat["colors"]:
                errs.append(f"{iid}: unknown color {L.get('color')}")
            if L.get("material") not in cat["materials"]:
                errs.append(f"{iid}: unknown material {L.get('material')}")
            if not PATH_RE.match(L.get("path", "") + " "):
                errs.append(f"{iid}: path must be M/L/Z polygons")
                continue
            rings = parse_path(L["path"])
            xs = [x for r in rings for x, _ in r]
            ys = [y for r in rings for _, y in r]
            if max(xs) - min(xs) > w + 0.005 or max(ys) - min(ys) > h + 0.005:
                errs.append(f"{iid}: layer exceeds size_m")
            area = abs(sum(ring_area(r) for r in rings))
            if abs(area - L.get("area_m2", area)) > 0.02 * max(area, 0.01):
                errs.append(f"{iid}: area_m2 {L.get('area_m2')} != path area {area:.4f}")
        if it.get("symmetry", 1) not in (0, 1, 2, 4):
            errs.append(f"{iid}: symmetry must be 0, 1, 2 or 4")
        if it.get("default_color") not in cat["colors"]:
            errs.append(f"{iid}: default_color unknown")
    for k, ls in cat["line_styles"].items():
        if ls.get("color") not in cat["colors"]:
            errs.append(f"line style {k}: unknown color")
        if not 0.05 <= ls.get("width_m", 0) <= 1.0:
            errs.append(f"line style {k}: width out of range")
        if not ls.get("source"):
            errs.append(f"line style {k}: missing source")
    return errs


def load_catalog(path=None):
    path = path or os.environ.get("AVIOWEAVE_DECALS_CATALOG") or DEFAULT_PATH
    cat = json.load(open(path))
    errs = validate(cat)
    if errs:
        raise ValueError("invalid catalog: " + "; ".join(errs[:5]))
    cat["_by_id"] = {it["id"]: it for it in cat["items"]}
    return cat
