"""Build catalog/catalog.json from the shape definitions below.

Every shape is drawn here in code from published dimensions (feet and inches converted to meters), never traced
from a drawing or photo. Strokes are buffered center lines (shapely), so letters and symbols stay simple and the
stroke widths match the cited figures.

Coordinates: meters, x to the right, y forward (the direction a driver or pilot reads the marking; "up" in plan
view). Each shape is centered on its bounding box. Paths use SVG syntax (M/L/Z only, even-odd fill).

usage: python tools/build_catalog.py            (writes catalog/catalog.json + docs/catalog.svg + docs/CATALOG.md)
       python tools/build_catalog.py --check    (fails if the committed files are stale)
"""
import json
import math
import os
import sys

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

FT = 0.3048
IN = 0.0254
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_VERSION = "0.2.0"

MUTCD09 = "https://mutcd.fhwa.dot.gov/htm/2009/part3/part3b.htm"
MUTCD09A = "https://mutcd.fhwa.dot.gov/htm/2009/part3/part3a.htm"
MUTCD11 = "https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/Part3.pdf"
SHS_PAVE = "https://mutcd.fhwa.dot.gov/SHSe/pavement.pdf"
AC5340 = "https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5340-1"
AC5300 = "https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5300-13"
AC2035 = "https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_20-35C.pdf"
AC5390 = "https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_150_5390_2D_Heliports.pdf"
AIM23 = "https://faa.gov/air_traffic/publications/atpubs/aip_html/chap2_section_3.html"


# ---------------------------------------------------------------- geometry helpers (feet in, shapely out)

def P(pts):
    return Polygon([(x * FT, y * FT) for x, y in pts])


def stroke(pts, width_in, cap="flat", join="mitre"):
    cs = {"flat": "flat", "round": "round", "square": "square"}[cap]
    return LineString([(x * FT, y * FT) for x, y in pts]).buffer(width_in * IN / 2, cap_style=cs, join_style=join,
                                                                   mitre_limit=3)


def ring(cx, cy, r_out, r_in, n=64):
    c = Point(cx * FT, cy * FT)
    return c.buffer(r_out * FT, quad_segs=n // 4).difference(c.buffer(r_in * FT, quad_segs=n // 4))


def disc(cx, cy, r, n=64):
    return Point(cx * FT, cy * FT).buffer(r * FT, quad_segs=n // 4)


def band(cx, cy, r_in, r_out, a0, a1, n=24):
    """Annular sector between angles a0..a1 (degrees, CCW from +x)."""
    outer = [(cx + r_out * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
              cy + r_out * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    inner = [(cx + r_in * math.cos(math.radians(a1 - (a1 - a0) * i / n)),
              cy + r_in * math.sin(math.radians(a1 - (a1 - a0) * i / n))) for i in range(n + 1)]
    return P(outer + inner)


def ellipse_ring(cx, cy, ax, ay, stroke_in):
    e = affinity.scale(Point(0, 0).buffer(1.0, quad_segs=24), ax * FT, ay * FT)
    e = affinity.translate(e, cx * FT, cy * FT)
    return e.difference(e.buffer(-stroke_in * IN))


def mirror_x(g):
    return affinity.scale(g, -1, 1, origin=(0, 0))


# ---------------------------------------------------------------- arrows (SHS ch. 10 / MUTCD 2009 Fig. 3B-24)
# Shaft 12 in. Head 3 ft wide. Through head 5 ft long with the barbs 0.6 ft behind the shaft joint.
# Turn: outer radius 39.375 in (3.28 ft), inner 27.563 in (2.30 ft) as labeled on SHS pages 10-8 and 10-10;
# turn head 2.75 ft long (read from the 1 ft grid of the same pages, about +-3 in).
R_OUT, R_IN, R_MID = 39.375 / 12, 27.563 / 12, (39.375 + 27.563) / 24
HEAD_W = 3.0


def through_arrow(total=9.5, head=5.0):
    tip = total
    return P([(-0.5, 0), (0.5, 0), (0.5, tip - head + 0.6), (HEAD_W / 2, tip - head), (0, tip),
              (-HEAD_W / 2, tip - head), (-0.5, tip - head + 0.6)])


def turn_branch(cy, head=2.75):
    """Left-turn branch leaving a 12 in shaft (x -0.5..0.5) at height cy and pointing -x."""
    cx = 0.5 - R_OUT
    ym = cy + R_MID
    arc = band(cx, cy, R_IN, R_OUT, 0, 90)
    neck = P([(cx, cy + R_IN), (cx, cy + R_OUT), (cx - 0.45, cy + R_OUT), (cx - 0.45, cy + R_IN)])
    tipx = cx - head
    headp = P([(cx - 0.45, cy + R_OUT), (cx + 0.15, ym + HEAD_W / 2), (tipx, ym), (cx + 0.15, ym - HEAD_W / 2),
               (cx - 0.45, cy + R_IN)])
    return unary_union([arc, neck, headp])


def left_arrow():
    cy = 8.0 - R_MID - HEAD_W / 2          # 8 ft overall height (Fig. 3B-24 B)
    shaft = P([(-0.5, 0), (0.5, 0), (0.5, cy), (-0.5, cy)])
    return unary_union([shaft, turn_branch(cy)])


def through_left_arrow():
    cy = 7.92 - R_MID - HEAD_W / 2         # turn head top at 7.92 ft (SHS 10-8 grid); 12.75 ft overall
    return unary_union([through_arrow(12.75, 5.0), turn_branch(cy)])


def uturn_left_arrow(cy=4.0, head=2.75):
    cx = 0.5 - R_OUT
    shaft = P([(-0.5, 0), (0.5, 0), (0.5, cy), (-0.5, cy)])
    arc = band(cx, cy, R_IN, R_OUT, 0, 180)
    lx0, lx1 = cx - R_OUT, cx - R_IN
    neck = P([(lx0, cy), (lx1, cy), (lx1, cy - 0.45), (lx0, cy - 0.45)])
    xm = cx - R_MID
    headp = P([(lx1, cy - 0.45), (xm + HEAD_W / 2, cy + 0.15), (xm, cy - head), (xm - HEAD_W / 2, cy + 0.15),
               (lx0, cy - 0.45)])
    return unary_union([shaft, arc, neck, headp])


# ---------------------------------------------------------------- block letters for word markings
# 8 ft tall elongated letters, 2.33 ft wide, 10 in strokes: proportions of the SHS ch. 10 alphabet (pages 10-1..10-7,
# read from the drawing grid). Our own simplified block letterforms, not traced and not a font.
LH, LW, LS = 8.0, 2.33, 10.0
SI = LS / 12 / 2        # half stroke in feet


def letter(ch):
    w, h, s = LW, LH, SI
    if ch == "S":
        return stroke([(w, h - s), (s, h - s), (s, h / 2), (w - s, h / 2), (w - s, s), (0, s)], LS)
    if ch == "T":
        return unary_union([stroke([(0, h - s), (w, h - s)], LS), stroke([(w / 2, h - s), (w / 2, 0)], LS)])
    if ch == "O":
        return box(0, 0, w * FT, h * FT).difference(box(2 * s * FT, 2 * s * FT, (w - 2 * s) * FT, (h - 2 * s) * FT))
    if ch == "P":
        return unary_union([stroke([(s, 0), (s, h - s)], LS),
                            stroke([(s, h - s), (w - s, h - s), (w - s, h * 0.55), (s, h * 0.55)], LS)])
    if ch == "N":
        return unary_union([stroke([(s, 0), (s, h)], LS), stroke([(w - s, 0), (w - s, h)], LS),
                            stroke([(s, h), (w - s, 0)], LS)])
    if ch == "L":
        return unary_union([stroke([(s, h), (s, s)], LS), stroke([(0, s), (w, s)], LS)])
    if ch == "Y":
        return unary_union([stroke([(s, h), (w / 2, h * 0.45)], LS), stroke([(w - s, h), (w / 2, h * 0.45)], LS),
                            stroke([(w / 2, h * 0.48), (w / 2, 0)], LS)]).intersection(box(0, 0, w * FT, h * FT))
    raise KeyError(ch)


def word(text, gap=0.6):
    parts = []
    for i, ch in enumerate(text):
        parts.append(affinity.translate(letter(ch), i * (LW + gap) * FT, 0))
    return unary_union(parts)


# ---------------------------------------------------------------- symbols

def isa_symbol():
    """Wheelchair symbol, 24 x 28 in box, 3 in strokes (SHS 10-22 / MUTCD 2009 Fig. 3B-22 standard size).
    Our own simplified drawing of the International Symbol of Accessibility, not traced."""
    i = 1 / 12
    head = disc(13.5 * i, 25.2 * i, 2.6 * i)
    torso = stroke([(12.5 * i, 21.5 * i), (11.2 * i, 12.5 * i)], 3)
    arm = stroke([(12.0 * i, 17.8 * i), (17.5 * i, 17.8 * i)], 3)
    seat = stroke([(11.2 * i, 12.5 * i), (18.0 * i, 12.5 * i), (20.5 * i, 4.5 * i), (23.5 * i, 4.5 * i)], 3)
    wheel = ring(9.0 * i, 9.0 * i, 9.0 * i, 6.0 * i).difference(band(9.0 * i, 9.0 * i, 0, 10 * i, 25, 75))
    g = unary_union([head, torso, arm, seat, wheel])
    return g.intersection(box(0, 0, 24 * IN, 28 * IN))


def isa_background():
    """Blue square with a white border behind the symbol (MUTCD 2009 Fig. 3B-22 option). 5 ft square and 3 in
    border are our assumption; MUTCD shows the option without fixing the square size."""
    sq = box(0, 0, 5 * FT, 5 * FT)
    border = sq.difference(sq.buffer(-3 * IN, join_style="mitre"))
    return sq.buffer(-3 * IN, join_style="mitre"), border


def bike_symbol():
    """Bicycle, 72 in tall x 40 in wide (SHS 10-16 'bicycle lane symbol'), 4 in strokes. Our own simplified drawing."""
    i = 1 / 12
    wl = ellipse_ring(7 * i, 16 * i, 7 * i, 16 * i, 4)
    wr = ellipse_ring(33 * i, 16 * i, 7 * i, 16 * i, 4)
    frame = stroke([(7 * i, 16 * i), (16 * i, 40 * i), (30 * i, 40 * i), (33 * i, 16 * i)], 4)
    down = stroke([(16 * i, 40 * i), (21 * i, 18 * i), (30 * i, 40 * i)], 4)
    seat_post = stroke([(16 * i, 40 * i), (14 * i, 50 * i)], 4)
    seat = stroke([(10 * i, 51 * i), (18 * i, 51 * i)], 4)
    fork = stroke([(33 * i, 16 * i), (29 * i, 58 * i)], 4)
    bars = stroke([(29 * i, 58 * i), (31 * i, 64 * i), (24 * i, 70 * i)], 4)
    g = unary_union([wl, wr, frame, down, seat_post, seat, fork, bars])
    return g.intersection(box(0, 0, 40 * IN, 72 * IN))


# ---------------------------------------------------------------- airport and road additions (0.2.0)

def radial_spoke(angle_deg, length_ft, base_w_ft):
    """Thin tapered stripe from the origin outward, used to build a compass rose."""
    a = math.radians(angle_deg)
    dx, dy = math.cos(a), math.sin(a)
    px, py = -dy, dx
    bw = base_w_ft / 2
    tip = (dx * length_ft, dy * length_ft)
    b1, b2 = (px * bw, py * bw), (-px * bw, -py * bw)
    return P([b1, tip, b2])


def compass_rose(r_cardinal=30.0, r_intermediate=20.0, hub_r=1.5):
    """12 radial stripes every 30 degrees (AC 150/5300-13B Sec. 6.9, Figure 6-2): a compass calibration pad's
    radial markings, labeled MN, 030, 060...330 around the pad. The 4 cardinal radials (every 3rd of the 12,
    at 90 degree spacing) are drawn longer/wider than the 8 intermediate ones purely for the aerial look; the AC
    does not specify this, nor a pad diameter (it varies with the design aircraft)."""
    parts = [disc(0, 0, hub_r)]
    for k in range(12):
        ang = k * 30
        cardinal = (k % 3 == 0)
        parts.append(radial_spoke(ang, r_cardinal if cardinal else r_intermediate, 2.5 if cardinal else 1.5))
    return unary_union(parts)


def dashed_row(half_width_ft, dash_ft, gap_ft, line_w_ft, centered=True):
    """A single dashed transverse line across +-half_width_ft, dash centered at x=0."""
    period = dash_ft + gap_ft
    n = int(math.ceil(half_width_ft / period)) + 2
    parts = []
    for k in range(-n, n + 1):
        s = -dash_ft / 2 + k * period if centered else k * period
        x0, x1 = max(s, -half_width_ft), min(s + dash_ft, half_width_ft)
        if x1 - x0 > 0.05:
            parts.append(box(x0 * FT, -line_w_ft / 2 * FT, x1 * FT, line_w_ft / 2 * FT))
    return unary_union(parts)


def heliport_h(height_ft, width_ft, stroke_in):
    """Our own simplified block letter H, not traced or a font."""
    s = stroke_in / 12 / 2
    left = stroke([(-width_ft / 2, -height_ft / 2), (-width_ft / 2, height_ft / 2)], stroke_in)
    right = stroke([(width_ft / 2, -height_ft / 2), (width_ft / 2, height_ft / 2)], stroke_in)
    bar = stroke([(-width_ft / 2, 0), (width_ft / 2, 0)], stroke_in)
    return unary_union([left, right, bar])


def plus_cross(arm_len_ft, arm_w_ft):
    h = P([(-arm_w_ft / 2, -arm_len_ft / 2), (arm_w_ft / 2, -arm_len_ft / 2), (arm_w_ft / 2, arm_len_ft / 2),
          (-arm_w_ft / 2, arm_len_ft / 2)])
    v = P([(-arm_len_ft / 2, -arm_w_ft / 2), (arm_len_ft / 2, -arm_w_ft / 2), (arm_len_ft / 2, arm_w_ft / 2),
          (-arm_len_ft / 2, arm_w_ft / 2)])
    return unary_union([h, v])


def chevron_unit(width_ft=8.0, stroke_in=12.0):
    """One white chevron, point toward -y (approaching traffic): MUTCD 11th Ed. (2023) Section 3B.25, used in
    gore/neutral areas between tapering channelizing lines (the tapering lines themselves are two ordinary
    line-style polylines drawn convergent, not a new shape)."""
    half = width_ft / 2
    apex = (0, -width_ft * 0.55)
    left = stroke([(-half, 0), apex], stroke_in)
    right = stroke([(half, 0), apex], stroke_in)
    return unary_union([left, right])


def median_nose_hatch(count=3, stripe_len_ft=6.0, stroke_in=12.0, spacing_ft=3.0):
    """3 diagonal hatch stripes set back from a channelizing island/median nose point, 45 degrees, white.
    MUTCD 11th Ed. (2023) Section 3B.25: diagonal markings at least 12 in wide for >=45 mph roads (8 in below
    45 mph, 4 in in no-parking zones); angle about 30-45 degrees to the lines they cross; spacing by engineering
    judgment (we use 3 ft, a commonly applied value, not a federal minimum)."""
    half = stripe_len_ft / (2 * math.sqrt(2))
    parts = []
    for i in range(count):
        off = (i - (count - 1) / 2) * spacing_ft
        parts.append(stroke([(-half + off, -half), (half + off, half)], stroke_in))
    return unary_union(parts)


def no_parking_hatch_box(length_ft=12.0, width_ft=8.0, border_in=4.0, stripe_in=4.0, n=5):
    """Outlined box with diagonal cross-hatch stripes: MUTCD 11th Ed. (2023) Section 3B.25 paragraph 11, diagonal
    markings used in no-parking zones may be 4 in wide. The box outline, its size and the stripe count/spacing are
    our own choice (MUTCD marks a zone with diagonal lines; it does not define an enclosing box or a fixed size)."""
    outer = box(-length_ft / 2 * FT, -width_ft / 2 * FT, length_ft / 2 * FT, width_ft / 2 * FT)
    border = outer.difference(outer.buffer(-border_in * IN, join_style="mitre"))
    inner = outer.buffer(-border_in * IN, join_style="mitre")
    stripes = []
    step = length_ft / n
    for i in range(-1, n + 1):
        t = (-length_ft / 2 + (i + 0.5) * step) * FT
        line = LineString([(t - width_ft * FT, -width_ft / 2 * FT), (t + width_ft * FT, width_ft / 2 * FT)])
        stripes.append(line.buffer(stripe_in * IN / 2, cap_style="flat").intersection(inner))
    return unary_union([border] + stripes)


def oak_leaf():
    """Best-effort stylized oak leaf outline for a Front Royal, VA 'Festival of Leaves' wayfinding pavement
    marker Lewis photographed (town square parking lot toward the White Picket Fence location). This is a
    municipal/tourism decal, not a national standard: no FAA or MUTCD document fixes its shape or size. Replace
    with traced artwork from the real photo when available."""
    body = affinity.scale(Point(0, 0.1).buffer(1.0, quad_segs=24), 0.9 * FT, 1.5 * FT)
    notch1 = Point(-0.75 * FT, 0.9 * FT).buffer(0.3 * FT)
    notch2 = Point(0.75 * FT, 0.3 * FT).buffer(0.3 * FT)
    notch3 = Point(-0.7 * FT, -0.5 * FT).buffer(0.3 * FT)
    leaf = body.difference(notch1).difference(notch2).difference(notch3)
    vein = stroke([(0, -1.5), (0, 1.5)], 1.5)
    v1 = stroke([(0, -0.3), (0.55, 0.3)], 1.0)
    v2 = stroke([(0, 0.4), (-0.55, 1.0)], 1.0)
    v3 = stroke([(0, -0.9), (0.45, -0.5)], 1.0)
    return unary_union([leaf, vein, v1, v2, v3])


# ---------------------------------------------------------------- catalog content

def colors():
    note = ("Approximate sRGB for display only; the governing chromaticity limits are in 23 CFR 655 Subpart F "
            "(FHWA color specifications for retroreflective sign and pavement marking materials).")
    return {
        "mutcd_white": {"srgb": [236, 236, 230], "note": note},
        "mutcd_yellow": {"srgb": [232, 178, 32], "note": note},
        "mutcd_blue": {"srgb": [20, 82, 160], "note": note},
        "faa_yellow": {"srgb": [232, 178, 32], "note": "Airport yellow (AC 150/5340-1M ch. 1 refers to Federal Standard "
                                                     "595 color 33538); sRGB here is approximate."},
        "black": {"srgb": [22, 22, 22], "note": "Contrast outline / black paint."},
        "iron": {"srgb": [64, 62, 60], "note": "Cast iron, weathered; approximate."},
        "concrete": {"srgb": [168, 166, 158], "note": "Precast concrete; approximate."},
    }


def materials():
    return {
        "paint": {"kind": "paint", "roughness": 0.62, "metalness": 0.0, "wear": 0.0,
                  "note": "Waterborne traffic paint with glass beads."},
        "thermoplastic": {"kind": "paint", "roughness": 0.5, "metalness": 0.0, "wear": 0.0, "thickness_mm": 3,
                          "note": "Hot-applied thermoplastic: slightly glossier and raised."},
        "worn_paint": {"kind": "paint", "roughness": 0.75, "metalness": 0.0, "wear": 0.45,
                       "note": "Same paint, faded and broken up by tire wear (procedural mask)."},
        "raised_marker": {"kind": "plastic", "roughness": 0.35, "metalness": 0.0, "wear": 0.0,
                          "note": "Retroreflective raised pavement marker (plastic shell)."},
        "cast_iron": {"kind": "metal", "roughness": 0.55, "metalness": 0.7, "pattern": "diamond",
                      "note": "Cast iron lid with a raised diamond tread (procedural normal map)."},
        "cast_iron_grate": {"kind": "metal", "roughness": 0.6, "metalness": 0.7, "pattern": "slots",
                            "note": "Cast iron grate with slots (procedural normal and darkening)."},
        "concrete": {"kind": "mineral", "roughness": 0.9, "metalness": 0.0, "note": "Precast concrete rim."},
    }


def src(doc, where, url, note=None):
    d = {"document": doc, "where": where, "url": url}
    if note:
        d["note"] = note
    return d


def items():
    """Return list of (meta, layers) with layers = [(geometry, color, material)]."""
    out = []

    def add(meta, layers):
        out.append((meta, layers))

    fig324 = "MUTCD 2009 Section 3B.20 and Figure 3B-24; detail drawings in Standard Highway Signs (SHS) ch. 10"
    add(dict(id="arrow-through", name="Lane-use arrow, through", category="marking", tags=["arrow", "lane-use"],
             source=src("FHWA MUTCD 2009 Edition + SHS 2004/2012 Supplement, Pavement Markings chapter",
                        fig324 + ", page 10-10 (9.5 ft through arrow)", SHS_PAVE),
             dims_note="9.5 ft long, 12 in shaft; 3 ft head width read from the drawing grid (+-3 in).",
             variants=[{"id": "low-speed", "scale": 0.67, "note": "Fig. 3B-24 note 1: may be reduced about one-third "
                                                                     "for low-speed urban conditions."}]),
        [(through_arrow(), "mutcd_white", "paint")])
    add(dict(id="arrow-left", name="Lane-use arrow, left turn", category="marking", tags=["arrow", "lane-use"],
             source=src("FHWA MUTCD 2009 Edition + SHS", fig324 + ", page 10-10 (8 ft turn arrow, R 39.375/27.563 in)",
                        SHS_PAVE),
             dims_note="8 ft tall, 12 in shaft, turn radii as labeled; head length read from the grid.",
             variants=[{"id": "low-speed", "scale": 0.67, "note": "Fig. 3B-24 note 1."}]),
        [(left_arrow(), "mutcd_white", "paint")])
    add(dict(id="arrow-right", name="Lane-use arrow, right turn", category="marking", tags=["arrow", "lane-use"],
             source=src("FHWA MUTCD 2009 Edition + SHS", fig324 + " (mirror image of the left arrow)", SHS_PAVE),
             dims_note="Mirror of arrow-left.", variants=[{"id": "low-speed", "scale": 0.67, "note": "Fig. 3B-24 note 1."}]),
        [(mirror_x(left_arrow()), "mutcd_white", "paint")])
    add(dict(id="arrow-through-left", name="Lane-use arrow, through and left", category="marking",
             tags=["arrow", "lane-use", "combo"],
             source=src("FHWA MUTCD 2009 Edition + SHS", fig324 + ", page 10-8 (12.75 ft combination arrow)", SHS_PAVE),
             dims_note="12.75 ft long; branch height read from the grid.",
             variants=[{"id": "low-speed", "scale": 0.67, "note": "Fig. 3B-24 note 1."}]),
        [(through_left_arrow(), "mutcd_white", "paint")])
    add(dict(id="arrow-through-right", name="Lane-use arrow, through and right", category="marking",
             tags=["arrow", "lane-use", "combo"],
             source=src("FHWA MUTCD 2009 Edition + SHS", fig324 + " (mirror image)", SHS_PAVE),
             dims_note="Mirror of arrow-through-left.",
             variants=[{"id": "low-speed", "scale": 0.67, "note": "Fig. 3B-24 note 1."}]),
        [(mirror_x(through_left_arrow()), "mutcd_white", "paint")])
    add(dict(id="arrow-uturn-left", name="Lane-use arrow, U-turn", category="marking", tags=["arrow", "lane-use"],
             source=src("FHWA MUTCD 11th Edition (2023), Part 3 lane-use arrows", "U-turn arrow; our dimensions reuse "
                        "the 2009 turn-arrow radii and head", "https://mutcd.fhwa.dot.gov/kno_11th_Edition.htm"),
             approximate=True, dims_note="Approximate: built from the standard turn-arrow parts, 7.3 ft tall.",
             variants=[]),
        [(uturn_left_arrow(), "mutcd_white", "paint")])
    add(dict(id="stop-bar", name="Stop line", category="marking", tags=["transverse", "intersection"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.16 paragraph 08: stop lines should be 12 to 24 in wide",
                        MUTCD09),
             dims_note="24 in deep x one 12 ft lane; stretch along x to the real approach width.",
             parametric={"stretch_x": "approach width"},
             variants=[{"id": "12in", "scale_y": 0.5, "note": "12 in minimum width"}]),
        [(box(-6 * FT, -12 * IN, 6 * FT, 12 * IN), "mutcd_white", "thermoplastic")])
    add(dict(id="yield-triangle", name="Yield line triangle (shark tooth)", category="marking",
             tags=["transverse", "intersection"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.16 paragraph 09: base 12 to 24 in, height 1.5 x base",
                        MUTCD09),
             dims_note="24 in base, 36 in tall, pointing toward approaching traffic (-y).", variants=[]),
        [(P([(-1, 1.5), (1, 1.5), (0, -1.5)]), "mutcd_white", "thermoplastic")])
    xw = 10.0
    add(dict(id="crosswalk-standard", name="Crosswalk, two transverse lines", category="marking",
             tags=["crosswalk", "transverse"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.18 paragraphs 06-07: lines 6 to 24 in wide, crosswalk "
                        "not less than 6 ft wide; Figure 3B-19", MUTCD09),
             dims_note="Two 12 in lines enclosing a 10 ft crossing, one 12 ft lane long; stretch along x.",
             parametric={"stretch_x": "road width"}, variants=[]),
        [(unary_union([box(-6 * FT, (xw / 2 - 1) * FT, 6 * FT, xw / 2 * FT),
                       box(-6 * FT, -xw / 2 * FT, 6 * FT, (-xw / 2 + 1) * FT)]), "mutcd_white", "thermoplastic")])
    add(dict(id="crosswalk-continental", name="Crosswalk, continental (longitudinal bars)", category="marking",
             tags=["crosswalk"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.18 paragraph 15: bars 12 to 24 in wide, gaps 12 to 60 "
                        "in and not more than 2.5 x bar width; Figure 3B-19", MUTCD09),
             dims_note="24 in bars and gaps, 10 ft long, three bars per 12 ft lane; repeat along x.",
             parametric={"repeat_x": 4 * FT}, variants=[]),
        [(unary_union([box((-6 + 4 * k + 1) * FT, -5 * FT, (-6 + 4 * k + 3) * FT, 5 * FT) for k in range(3)]),
          "mutcd_white", "thermoplastic")])
    add(dict(id="word-stop", name="Word marking STOP", category="marking", tags=["word"],
             source=src("FHWA MUTCD 2009 Edition + SHS", "Section 3B.20 paragraph 05 (letters 6 ft or more) and "
                        "paragraph 14; elongated alphabet SHS pages 10-1..10-7", MUTCD09),
             dims_note="8 ft letters. Simplified block letters drawn in code, not a font: matches by outline only, "
                       "we never read the text.", variants=[]),
        [(word("STOP"), "mutcd_white", "thermoplastic")])
    add(dict(id="word-only", name="Word marking ONLY", category="marking", tags=["word"],
             source=src("FHWA MUTCD 2009 Edition + SHS", "Section 3B.20 paragraph 05; SHS pages 10-1..10-7", MUTCD09),
             dims_note="8 ft letters, simplified block letters drawn in code.", variants=[]),
        [(word("ONLY"), "mutcd_white", "thermoplastic")])
    add(dict(id="word-block", name="Word marking, generic block", category="marking", tags=["word", "generic"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.20: word markings, 6 ft or more letters", MUTCD09),
             approximate=True,
             dims_note="Stand-in for any word marking we do not transcribe (SLOW, XING, SCHOOL...): four vertical "
                       "letter bars. Lewis's rule: detect word areas, never read the text.", variants=[]),
        [(unary_union([affinity.translate(box(0, 0, LW * FT, LH * FT).difference(
            box(2 * SI * FT, 2 * SI * FT, (LW - 2 * SI) * FT, (LH - 2 * SI) * FT)).union(
            box(0, (LH / 2 - SI) * FT, LW * FT, (LH / 2 + SI) * FT)), k * (LW + 0.6) * FT, 0) for k in range(4)]),
          "mutcd_white", "worn_paint")])
    sym_bg, sym_border = isa_background()
    isa = isa_symbol()
    add(dict(id="isa-symbol", name="Accessible parking symbol (ISA)", category="parking", tags=["symbol", "ada"],
             source=src("FHWA MUTCD 2009 Edition + SHS", "Section 3B.20 paragraph 18, Figure 3B-22; SHS page 10-22: "
                        "symbol 28 x 24 in, 3 in stroke (special size 41 x 36 in, 4 in stroke)", MUTCD09),
             dims_note="Standard size. Simplified wheelchair figure drawn in code.",
             variants=[{"id": "special", "scale": 1.5, "note": "SHS special size, 41 x 36 in"}]),
        [(isa, "mutcd_white", "paint")])
    off = ((5 * FT - 24 * IN) / 2, (5 * FT - 28 * IN) / 2)
    add(dict(id="isa-blue-box", name="Accessible parking symbol on blue square", category="parking",
             tags=["symbol", "ada"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.20 paragraph 19 and Figure 3B-22 (blue background "
                        "with white border option)", MUTCD09),
             approximate=True, dims_note="5 ft square and 3 in border are assumptions; the symbol is standard size. "
                                         "The blue square is what NAIP shows (about 5 x 5 px).", variants=[]),
        [(sym_bg, "mutcd_blue", "paint"), (sym_border, "mutcd_white", "paint"),
         (affinity.translate(isa, *off), "mutcd_white", "paint")])
    add(dict(id="parking-stall-line", name="Parking stall line", category="parking", tags=["line", "parking"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.19 and Figure 3B-21 (parking space markings shall be "
                        "white); 4 in width from Section 3A.06 normal line", MUTCD09),
             approximate=True, dims_note="4 in x 18 ft; stall depth is a site design choice (typical 18 ft).",
             parametric={"stretch_y": "stall depth"}, variants=[]),
        [(box(-2 * IN, -9 * FT, 2 * IN, 9 * FT), "mutcd_white", "paint")])
    add(dict(id="bike-symbol", name="Bicycle lane symbol", category="marking", tags=["symbol", "bike"],
             source=src("FHWA MUTCD 2009 Edition + SHS", "Section 9C.04 and Figure 9C-3; SHS page 10-16: bicycle "
                        "symbol 72 in tall", "https://mutcd.fhwa.dot.gov/htm/2009/part9/part9c.htm"),
             dims_note="72 x 40 in, 4 in strokes. Simplified bicycle drawn in code.", variants=[]),
        [(bike_symbol(), "mutcd_white", "thermoplastic")])

    # ---- airport
    tee = unary_union([box(-11 * FT, -3 * IN, 11 * FT, 3 * IN), box(-3 * IN, -18 * FT, 3 * IN, 0)])
    add(dict(id="tiedown-tee", name="Aircraft tiedown tee", category="airport", tags=["tiedown", "apron"],
             source=src("FAA AC 150/5300-13B Airport Design (Change 1, 2024)", "Appendix E, paragraph E.2.3.2: "
                        "commonly a 6 in yellow striped tee marking showing the wing axis and tail; wing anchors at "
                        "the stripe ends, spaced at least half the wingspan of the critical aircraft", AC5300),
             approximate=True,
             dims_note="6 in stripes (cited). 22 ft wing bar and 18 ft tail stem are assumptions (at least half of a "
                       "36 ft light-single wingspan; the pilot airport's tees measure about 7 x 6 m on NAIP); real "
                       "ramps vary, so matches carry a scale.",
             variants=[{"id": "white", "color": "mutcd_white", "note": "Some ramps paint tiedowns white "
                                                                       "(AC 20-35C: white or yellow paint)."}]),
        [(tee, "faa_yellow", "paint")])
    add(dict(id="tiedown-anchor", name="Tiedown anchor with painted ring", category="airport",
             tags=["tiedown", "apron", "metal"],
             source=src("FAA AC 20-35C Tiedown Sense (1983)", "Paragraph 7: anchor locations marked with white or "
                        "yellow paint; concrete-paved anchor casting 10 in diameter in a 2 ft troweled depression",
                        AC2035),
             approximate=True, dims_note="10 in iron casting (cited); 3 ft painted ring with 6 in stroke assumed.",
             variants=[]),
        [(ring(0, 0, 1.5, 1.0), "faa_yellow", "paint"), (disc(0, 0, 5 / 12), "iron", "cast_iron")])
    hs_parts = [box(-12.5 * FT, -3.5 * FT, 12.5 * FT, -2.5 * FT), box(-12.5 * FT, -1.5 * FT, 12.5 * FT, -0.5 * FT)]
    for row in (0.5, 2.5):
        for k in range(-3, 4):
            x0, x1 = max(-1.5 + 6 * k, -12.5), min(1.5 + 6 * k, 12.5)
            if x1 - x0 > 0.05:
                hs_parts.append(box(x0 * FT, row * FT, x1 * FT, (row + 1) * FT))
    add(dict(id="hold-short-pattern-a", name="Runway holding position marking (Pattern A)", category="airport",
             tags=["hold-short", "taxiway"],
             source=src("FAA AC 150/5340-1M Change 1 (2020)", "Paragraph 3.3.4.1 and Figure A-13: two continuous and "
                        "two dashed yellow lines, 12 in wide with 12 in spaces, dashes and spaces 3 ft; a dash is "
                        "centered on the taxiway centerline", AC5340),
             dims_note="One 25 ft taxiway width; solid lines on the holding side (-y), dashed toward the runway (+y). "
                       "Stretch along x to the real taxiway width.",
             parametric={"stretch_x": "taxiway width"},
             variants=[{"id": "6in", "scale_y": 0.5, "note": "Paragraph 3.3.4.1: 6 in lines and spaces allowed at "
                                                           "airports without a tower that are not Part 139."}]),
        [(unary_union(hs_parts), "faa_yellow", "paint")])
    hsi = dashed_row(12.5, 3.0, 3.0, 1.0)
    add(dict(id="hold-short-intersection", name="Holding position marking, taxiway/taxiway intersection",
             category="airport", tags=["hold-short", "taxiway"],
             source=src("FAA AC 150/5340-1M Change 1 (2020) + AIM Para 2-3-3",
                        "Holding position markings for intersecting taxiways consist of a single dashed yellow "
                        "line, 1 ft wide, with 3 ft dashes and 3 ft gaps, extending across the taxiway width; used "
                        "where ATC holds aircraft short of a taxiway intersection (not covered by Pattern A, which "
                        "is the runway holding position marking)", AIM23),
             dims_note="One 25 ft taxiway width; stretch along x to the real taxiway width.",
             parametric={"stretch_x": "taxiway width"}, variants=[]),
        [(hsi, "faa_yellow", "paint")])
    rose = compass_rose()
    add(dict(id="compass-rose-12pt", name="Compass calibration pad rose (12 point)", category="airport",
             tags=["compass-rose", "apron", "calibration-pad"],
             source=src("FAA AC 150/5300-13B Airport Design (Change 1, 2024)",
                        "Section 6.9 and Figure 6-2: compass calibration pad with radial markings every 30 degrees "
                        "(labeled MN, 030, 060...330 -- 12 radials total); pad diameter and radial color/width are "
                        "not fixed, left to the design helicopter/aircraft and the airport operator", AC5300),
             approximate=True,
             dims_note="60 ft across the 4 longer cardinal radials, 40 ft across the 8 shorter intermediate ones: "
                       "our own proportions for the aerial look, not specified by the AC (which leaves pad size to "
                       "the user aircraft). Matches the faint star-shaped mark on the pilot airport's apron.",
             variants=[]),
        [(rose, "faa_yellow", "paint")])
    apron_lead = dashed_row(11.0, 2.0, 2.0, 0.5)
    add(dict(id="hangar-door-dash-line", name="Hangar apron short-dash guide line", category="airport",
             tags=["apron", "hangar", "dash"],
             source=src("FAA AC 150/5340-1M Change 1 (2020)",
                        "Non-movement area boundary marking: two yellow lines (one solid, one dashed), 6 in wide, "
                        "6 in apart; the dashed line's dashes are 3 ft long with 3 ft spacing. We use only the "
                        "short-dash component as a guide line painted in front of hangar doors (visible as faint "
                        "short dashes on the pilot airport's hangar apron); the paired solid line is not drawn here.",
                        AC5340),
             approximate=True,
             dims_note="6 in wide, 3 ft dash / 3 ft gap (cited); the 22 ft run length shown here is a stand-in, "
                       "real hangar-front lines vary with door width. Distinct from apron-edge-dashed-yellow's "
                       "much longer 15 ft dashes.",
             variants=[]),
        [(apron_lead, "faa_yellow", "paint")])
    D = 30.0  # design helicopter controlling dimension, assumed (typical light single/light twin)
    tlof = ring(0, 0, D / 2, D / 2 - 1.0)
    fato_r = 1.5 * D / 2
    n_fato = 24  # dash + gap arcs around the FATO perimeter (5 ft dash, 5-6 ft gap, cited)
    dash_deg = 360 / n_fato * (5.0 / (5.0 + 5.5))
    fato_dashes = [band(0, 0, fato_r - 0.5, fato_r + 0.5, k * 360 / n_fato, k * 360 / n_fato + dash_deg)
                   for k in range(n_fato)]
    fato_ring = unary_union(fato_dashes)
    tdpc = ring(0, 0, D / 4 + 0.75, D / 4 - 0.75)
    cross = plus_cross(16.0, 3.0)
    h_letter = heliport_h(5.0, 3.5, 6.0)
    h_letter = affinity.translate(h_letter, 0, 3.0 * FT)
    add(dict(id="helipad-standard", name="Helipad marking, FAA standard (TLOF, TDPC, cross and H)",
             category="airport", tags=["helipad", "heliport", "tlof"],
             source=src("FAA AC 150/5390-2D Heliport Design (2023) + EB 105A (2024)",
                        "Section 4.4: TLOF perimeter is a solid white line 12 in wide; FATO perimeter is a dashed "
                        "white line 12 in wide, 5 ft dashes with 5-6 ft gaps; Touchdown/Positioning Circle (TDPC) "
                        "is a yellow circle, inner diameter 1/2 D, line width 18 in; Figure 4-3 (HOSPITAL "
                        "Heliport): TLOF marked with an H in a white cross", AC5390),
             approximate=True,
             dims_note="D (design helicopter controlling dimension) assumed 30 ft, a typical light helicopter; "
                       "FATO diameter 1.5 x D per AC 150/5390-2A's general aviation minimum. Every line width "
                       "(TLOF 12 in solid, FATO 12 in dashed 5 ft/5-6 ft, TDPC 18 in) is cited; the overall pad "
                       "size scales with the actual design aircraft at a real site.",
             variants=[]),
        [(fato_ring, "mutcd_white", "paint"), (tlof, "mutcd_white", "paint"), (tdpc, "faa_yellow", "paint"),
         (cross, "mutcd_white", "paint"), (h_letter, "black", "paint")])
    add(dict(id="helipad-simplified", name="Helipad marking, simplified civilian (circle and cross only)",
             category="airport", tags=["helipad", "heliport", "tlof", "simplified"],
             source=src("Common civilian practice (not an AC 150/5390-2 standard)",
                        "Many small hospital and private pads simplify the full FAA marking (dashed FATO ring, "
                        "TDPC, H) to a single painted ring and a plain white cross, as photographed at the Front "
                        "Royal, VA area hospital and the nearby former hospital site; AC 150/5390-2D's own dashed "
                        "circle, TDPC and H sizes still inform this item's proportions", AC5390),
             approximate=True,
             dims_note="Outer ring and cross use the same assumed 30 ft D as helipad-standard; no dashes, no TDPC, "
                       "no H. Matches the old-hospital aerial (plain cross, no ring) when the ring layer is hidden.",
             variants=[]),
        [(ring(0, 0, D / 2, D / 2 - 1.0), "mutcd_white", "paint"), (plus_cross(16.0, 3.0), "mutcd_white", "paint")])

    # ---- road markings (MUTCD 11th Edition, 2023)
    chevron = chevron_unit()
    add(dict(id="channelizing-chevron", name="Channelizing chevron (gore / neutral area)", category="marking",
             tags=["median", "channelizing", "chevron"],
             source=src("FHWA MUTCD 11th Edition (2023)",
                        "Section 3B.25: chevron markings shall be white, point toward approaching traffic, used in "
                        "gore/neutral areas and flush median islands; the tapering lines on each side are two "
                        "ordinary channelizing line-style runs (not a new shape), e.g. US-340/55/522's painted "
                        "median tapering to a point with chevrons between the lines", MUTCD11),
             approximate=True,
             dims_note="12 in strokes (cited minimum for >=45 mph roads); 8 ft chevron width and spacing are our "
                       "own choice (MUTCD leaves spacing to engineering judgment). Repeat along the median.",
             parametric={"repeat_y": 15 * FT}, variants=[]),
        [(chevron, "mutcd_white", "thermoplastic")])
    nose_hatch = median_nose_hatch()
    add(dict(id="median-nose-hatch", name="Channelizing island / median nose hatch marking", category="marking",
             tags=["median", "channelizing", "island", "diagonal"],
             source=src("FHWA MUTCD 11th Edition (2023)",
                        "Section 3B.25: diagonal markings at least 12 in wide (>=45 mph), used on approaches to "
                        "channelizing islands; matches the yellow-outlined median nose with two points and 3 "
                        "diagonal hatch lines set back from the point seen on US-340/55/522", MUTCD11),
             approximate=True,
             dims_note="12 in stroke (cited); 3 stripes, 45 degree angle and 3 ft spacing are our own choice for "
                       "this specific pattern (count and spacing are not fixed nationally).",
             variants=[]),
        [(nose_hatch, "mutcd_white", "thermoplastic")])
    twltl_nose = median_nose_hatch(count=3, stripe_len_ft=5.0, stroke_in=12.0, spacing_ft=2.0)
    add(dict(id="twltl-opening-hatch", name="Two-way left-turn lane opening, diagonal hatch", category="marking",
             tags=["median", "twltl", "diagonal"],
             source=src("FHWA MUTCD 11th Edition (2023)",
                        "Section 3B.05 (two-way left-turn lane) combined with Section 3B.25 (diagonal markings): "
                        "a yellow channelizing taper opening immediately into diagonal hatching before becoming a "
                        "center two-way left-turn lane, as seen on W 14th Street, Front Royal, VA", MUTCD11),
             approximate=True, dims_note="Same 12 in stroke convention as median-nose-hatch, tighter 2 ft spacing "
                                        "for a shorter opening taper; our own choice.", variants=[]),
        [(twltl_nose, "mutcd_yellow", "thermoplastic")])
    npbox = no_parking_hatch_box()
    add(dict(id="no-parking-hatch-box", name="No parking / no stopping cross-hatch zone", category="parking",
             tags=["no-parking", "hatch", "diagonal"],
             source=src("FHWA MUTCD 11th Edition (2023)",
                        "Section 3B.25 paragraph 11: diagonal markings used in no-parking zones or on roadways "
                        "under 25 mph may be 4 in wide", MUTCD11),
             approximate=True,
             dims_note="4 in stripes (cited, no-parking case); the 12 x 8 ft outlined box, border width and "
                       "stripe count are our own choice (MUTCD marks the zone with diagonal lines, not a box).",
             variants=[]),
        [(npbox, "mutcd_white", "paint")])
    add(dict(id="oak-leaf-marker-local", name="Festival of Leaves oak leaf wayfinding marker (local, non-standard)",
             category="marking", tags=["local", "non-standard", "wayfinding", "front-royal"],
             source=src("Local/municipal (Front Royal, VA Festival of Leaves)",
                        "A town wayfinding/decorative pavement marker Lewis photographed heading from the town "
                        "square parking lot toward the White Picket Fence location; not a national MUTCD or FAA "
                        "symbol, best-effort shape only", ""),
             approximate=True,
             dims_note="Best-effort stylized oak leaf, 2-3 colors assumed; refine against the real close-up photo "
                       "when available. Flagged non-standard: do not treat as a cited MUTCD/FAA dimension.",
             variants=[]),
        [(oak_leaf(), "mutcd_yellow", "paint")])

    # ---- utility (all sizes approximate: no single national standard)
    add(dict(id="manhole-24", name="Manhole cover, round 24 in", category="utility", tags=["cover", "metal"],
             source=src("Common practice", "24 in clear opening is a common US minimum for sewer manholes; frame "
                        "outer diameter assumed 32 in", "https://en.wikipedia.org/wiki/Manhole_cover"),
             approximate=True, dims_note="Approximate: 24 in lid in a 32 in frame.", variants=[
                 {"id": "36in", "scale": 1.4, "note": "Larger storm or utility manholes"}]),
        [(ring(0, 0, 16 / 12, 12 / 12), "iron", "cast_iron_grate"), (disc(0, 0, 12 / 12), "iron", "cast_iron")])
    add(dict(id="water-meter-box", name="Water meter box", category="utility", tags=["cover", "box"],
             source=src("Common practice", "Rectangular meter boxes are commonly about 13 x 24 in to 17 x 30 in; "
                        "we use 15 x 22 in for the lid", "https://en.wikipedia.org/wiki/Water_metering"),
             approximate=True, dims_note="Approximate: 15 x 22 in lid on an 18 x 25 in concrete rim.", variants=[]),
        [(box(-9 * IN, -12.5 * IN, 9 * IN, 12.5 * IN).difference(box(-7.5 * IN, -11 * IN, 7.5 * IN, 11 * IN)),
          "concrete", "concrete"), (box(-7.5 * IN, -11 * IN, 7.5 * IN, 11 * IN), "iron", "cast_iron")])
    add(dict(id="valve-box", name="Water valve box cover, round 8 in", category="utility", tags=["cover", "metal"],
             source=src("Common practice", "Small round valve box lids, typically 5-8 in", ""),
             approximate=True, dims_note="Approximate: 8 in lid.", variants=[]),
        [(disc(0, 0, 4 / 12), "iron", "cast_iron")])
    add(dict(id="storm-grate", name="Storm drain grate", category="utility", tags=["grate", "metal"],
             source=src("Common practice", "Rectangular inlet grates are commonly about 2 x 3 ft", ""),
             approximate=True, dims_note="Approximate: 24 x 36 in, long side along the gutter (+y).", variants=[]),
        [(box(-12 * IN, -18 * IN, 12 * IN, 18 * IN), "iron", "cast_iron_grate")])
    add(dict(id="hydrant-marker", name="Blue raised marker for a fire hydrant", category="utility",
             tags=["marker", "rpm"],
             source=src("Common practice", "Many fire codes and towns place a blue retroreflective raised pavement "
                        "marker near the road center line opposite a hydrant; not a MUTCD standard", ""),
             approximate=True, dims_note="Approximate: 4 in square, about 0.7 in tall; drawn flat.", variants=[]),
        [(box(-2 * IN, -2 * IN, 2 * IN, 2 * IN), "mutcd_blue", "raised_marker")])
    return out


def line_styles():
    """Parametric line runs: drawn along a fitted road outline, never as pixel shapes."""
    n4 = 4 * IN
    s3a = src("FHWA MUTCD 2009 Edition", "Section 3A.06: normal line 4 to 6 in; broken lines 10 ft segments and 30 ft "
              "gaps; dotted line extensions 2 ft segments and 2-6 ft gaps; dotted lane lines 3 ft / 9 ft", MUTCD09A)
    tw = src("FAA AC 150/5340-1M Change 1 (2020)", "Paragraph 4.2.5.1: taxiway centerline 6 in (or 12 in), yellow; "
             "Figure A-13: taxiway edge marking two 6 in lines with a 6 in space", AC5340)
    return {
        "lane-solid-white": {"color": "mutcd_white", "width_m": n4, "lines": 1, "pattern": None, "source": s3a},
        "lane-dashed-white": {"color": "mutcd_white", "width_m": n4, "lines": 1, "pattern": [10 * FT, 30 * FT],
                              "source": s3a},
        "lane-dotted-white": {"color": "mutcd_white", "width_m": n4, "lines": 1, "pattern": [3 * FT, 9 * FT],
                              "source": s3a},
        "extension-dotted-white": {"color": "mutcd_white", "width_m": n4, "lines": 1, "pattern": [2 * FT, 4 * FT],
                                   "source": s3a},
        "edge-solid-white": {"color": "mutcd_white", "width_m": n4, "lines": 1, "pattern": None, "source": s3a},
        "edge-solid-yellow": {"color": "mutcd_yellow", "width_m": n4, "lines": 1, "pattern": None, "source": s3a},
        "center-dashed-yellow": {"color": "mutcd_yellow", "width_m": n4, "lines": 1, "pattern": [10 * FT, 30 * FT],
                                 "source": s3a},
        "center-solid-yellow": {"color": "mutcd_yellow", "width_m": n4, "lines": 1, "pattern": None, "source": s3a,
                                "note": "Single solid yellow: what a double line looks like when it cannot be resolved."},
        "center-double-yellow": {"color": "mutcd_yellow", "width_m": n4, "lines": 2, "spacing_m": 8 * IN,
                                 "pattern": None, "source": s3a,
                                 "note": "Space between the two lines is 'discernible' in MUTCD; 4 in gap assumed."},
        "center-solid-dashed-yellow": {"color": "mutcd_yellow", "width_m": n4, "lines": 2, "spacing_m": 8 * IN,
                                       "pattern": None, "pattern_lines": [None, [10 * FT, 30 * FT]], "source": s3a},
        "wide-solid-white": {"color": "mutcd_white", "width_m": 8 * IN, "lines": 1, "pattern": None, "source": s3a},
        "taxiway-centerline": {"color": "faa_yellow", "width_m": 6 * IN, "lines": 1, "pattern": None, "source": tw},
        "taxiway-edge": {"color": "faa_yellow", "width_m": 6 * IN, "lines": 2, "spacing_m": 12 * IN,
                         "pattern": None, "source": tw},
        "runway-edge-white": {"color": "mutcd_white", "width_m": 36 * IN, "lines": 1, "pattern": None,
                              "source": src("FAA AC 150/5340-1M Change 1 (2020)",
                                            "Runway edge marking: two continuous white stripes, one along each "
                                            "runway edge, minimum width 36 in for runways 100 ft or wider (18 in "
                                            "on narrower runways); a runway's own two edges are drawn as two "
                                            "separate runs of this style, not a left/right pair of one style",
                                            AC5340)},
        "apron-edge-dashed-yellow": {"color": "faa_yellow", "width_m": 6 * IN, "lines": 2, "spacing_m": 6 * IN,
                                     "pattern": [15 * FT, 25 * FT],
                                     "source": src("FAA AC 150/5340-1M Change 1 (2020) + AIM Para 2-3-3",
                                                    "Dashed taxiway/taxilane edge marking, used where the "
                                                    "adjoining pavement is intended for aircraft use (e.g. an "
                                                    "apron): broken double yellow line, each line at least 6 in "
                                                    "wide, spaced 6 in apart edge-to-edge, dashes 15 ft long with "
                                                    "25 ft gaps -- the longer-dash boundary between a taxi lane "
                                                    "and the tiedown/prep area", AIM23)},
        "apron-boundary-dash-short": {"color": "faa_yellow", "width_m": 6 * IN, "lines": 1,
                                      "pattern": [3 * FT, 3 * FT],
                                      "source": src("FAA AC 150/5340-1M Change 1 (2020)",
                                                     "Non-movement area boundary marking's dashed component: 6 in "
                                                     "wide, 3 ft dashes with 3 ft gaps; used here as the "
                                                     "shorter-dash line painted in front of hangar doors (the "
                                                     "paired solid line is a separate run, not part of this "
                                                     "style)", AC5340)},
        "twltl-yellow": {"color": "mutcd_yellow", "width_m": 4 * IN, "lines": 2, "spacing_m": 3.6576,
                         "pattern": None, "pattern_lines": [[10 * FT, 30 * FT], None],
                         "source": src("FHWA MUTCD 11th Edition (2023)",
                                       "Section 3B.05: a two-way left-turn lane is bordered on each side by a "
                                       "normal-width broken yellow line (toward the TWLTL) and a normal-width "
                                       "solid yellow line (toward the adjacent through lane)",
                                       MUTCD11,
                                       "12 ft spacing (one line pair per side) is a typical TWLTL width (FHWA "
                                       "guidance: 10-16 ft, 12-14 ft common); MUTCD itself does not fix the lane "
                                       "width, only the marking treatment.")},
    }


# ---------------------------------------------------------------- serialization

def normalize(layers):
    allg = unary_union([g for g, _c, _m in layers])
    minx, miny, maxx, maxy = allg.bounds
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    return [(affinity.translate(g, -cx, -cy), c, m) for g, c, m in layers], (maxx - minx, maxy - miny)


def to_path(g, nd=3):
    polys = [g] if isinstance(g, Polygon) else list(g.geoms) if isinstance(g, MultiPolygon) else \
        [p for p in getattr(g, "geoms", []) if isinstance(p, Polygon)]
    parts = []
    for p in polys:
        if p.is_empty or p.area < 1e-6:
            continue
        p = orient(p.simplify(0.002), 1.0)
        for ringc in [p.exterior, *p.interiors]:
            pts = list(ringc.coords)[:-1]
            parts.append("M" + " L".join(f"{round(x, nd):g} {round(y, nd):g}" for x, y in pts) + " Z")
    return " ".join(parts)


def layer_entry(g, color, material):
    path = to_path(g)
    sys.path.insert(0, ROOT)
    from avioweave_decals.catalog import parse_path, ring_area
    area = abs(sum(ring_area(r) for r in parse_path(path)))
    return {"path": path, "color": color, "material": material, "area_m2": round(area, 4)}


# rotational symmetry order of what an aerial sees (0 = round): the matcher only searches 360/order degrees
SYMMETRY = {"stop-bar": 2, "crosswalk-standard": 2, "crosswalk-continental": 2, "isa-blue-box": 4,
            "parking-stall-line": 2, "tiedown-anchor": 0, "manhole-24": 0, "valve-box": 0, "water-meter-box": 2,
            "storm-grate": 2, "hydrant-marker": 4, "word-block": 2, "hold-short-intersection": 2,
            "channelizing-chevron": 2, "median-nose-hatch": 2, "twltl-opening-hatch": 2, "no-parking-hatch-box": 2}


def build():
    cat = {"catalog": "avioweave-decals", "version": CATALOG_VERSION,
           "units": "meters", "axes": "x right, y forward (reading/travel direction), origin at the bounding-box "
                                       "center; paths are SVG M/L/Z with even-odd fill, y up",
           "colors": colors(), "materials": materials(), "line_styles": line_styles(), "items": []}
    for meta, layers in items():
        layers, size = normalize(layers)
        entry = {"id": meta["id"], "name": meta["name"], "category": meta["category"], "tags": meta.get("tags", []),
                 "size_m": [round(size[0], 3), round(size[1], 3)],
                 "approximate": bool(meta.get("approximate", False)),
                 "dims_note": meta.get("dims_note", ""), "source": meta["source"],
                 "default_color": layers[0][1], "material": layers[0][2],
                 "layers": [layer_entry(g, c, m) for g, c, m in layers],
                 "variants": meta.get("variants", [])}
        entry["symmetry"] = SYMMETRY.get(meta["id"], 1)
        if meta.get("parametric"):
            entry["parametric"] = meta["parametric"]
        cat["items"].append(entry)
    return cat


def svg_sheet(cat):
    cols, cell = 6, 5.0
    rows = (len(cat["items"]) + cols - 1) // cols
    W, H = cols * cell, rows * (cell + 0.8)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{int(W * 40)}" '
           f'height="{int(H * 40)}" style="background:#3c3d40">']
    for k, it in enumerate(cat["items"]):
        cx, cy = (k % cols) * cell + cell / 2, (k // cols) * (cell + 0.8) + cell / 2
        s = min(1.0, (cell - 0.6) / max(it["size_m"]))
        out.append(f'<g transform="translate({cx} {cy}) scale({s} {-s})">')
        for L in it["layers"]:
            rgb = cat["colors"][L["color"]]["srgb"]
            out.append(f'<path fill-rule="evenodd" fill="rgb({rgb[0]},{rgb[1]},{rgb[2]})" d="{L["path"]}"/>')
        out.append("</g>")
        out.append(f'<text x="{cx}" y="{cy + cell / 2 + 0.35}" font-size="0.32" fill="#ddd" text-anchor="middle" '
                   f'font-family="sans-serif">{it["id"]} ({it["size_m"][0]:.2f} x {it["size_m"][1]:.2f} m'
                   f'{", scale " + format(s, ".2f") if s < 1 else ""})</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def md_table(cat):
    lines = ["# Catalog contents", "", f"Generated by `tools/build_catalog.py` (catalog {cat['version']}). "
             "Sizes are the bounding box in meters (x across, y along travel). Approximate = our own assumption where "
             "no standard fixes the size.", "", "![Every catalog item](catalog.svg)", "",
             "| id | category | size (m) | color / material | approximate | source |", "|---|---|---|---|---|---|"]
    for it in cat["items"]:
        s = it["source"]
        link = f"[{s['document']}]({s['url']})" if s["url"] else s["document"]
        lines.append(f"| `{it['id']}` | {it['category']} | {it['size_m'][0]:.2f} x {it['size_m'][1]:.2f} | "
                     f"{it['default_color']} / {it['material']} | {'yes' if it['approximate'] else 'no'} | "
                     f"{link}: {s['where']} |")
    lines += ["", "## Line styles (parametric runs along a road or taxiway outline)", "",
              "| id | color | width (m) | lines | pattern (dash, gap m) |", "|---|---|---|---|---|"]
    for k, v in cat["line_styles"].items():
        pat = "solid" if not v.get("pattern") else f"{v['pattern'][0]:.2f}, {v['pattern'][1]:.2f}"
        lines.append(f"| `{k}` | {v['color']} | {v['width_m']:.3f} | {v['lines']} | {pat} |")
    lines += ["", "Runway designation numbers and runway markings are not in this catalog: AvioWeave Sim already draws "
              "them from FAA NASR data (AC 150/5340-1M)."]
    return "\n".join(lines) + "\n"


def main():
    cat = build()
    files = {os.path.join(ROOT, "catalog", "catalog.json"): json.dumps(cat, indent=1) + "\n",
             os.path.join(ROOT, "docs", "catalog.svg"): svg_sheet(cat),
             os.path.join(ROOT, "docs", "CATALOG.md"): md_table(cat)}
    if "--check" in sys.argv:
        stale = [p for p, txt in files.items() if not os.path.exists(p) or open(p).read() != txt]
        if stale:
            print("stale:", *stale)
            sys.exit(1)
        print("catalog up to date:", len(cat["items"]), "items")
        return
    for p, txt in files.items():
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(txt)
    print(len(cat["items"]), "items,", len(cat["line_styles"]), "line styles")


if __name__ == "__main__":
    main()
