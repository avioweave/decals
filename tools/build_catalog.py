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
CATALOG_VERSION = "0.1.0"

MUTCD09 = "https://mutcd.fhwa.dot.gov/htm/2009/part3/part3b.htm"
MUTCD09A = "https://mutcd.fhwa.dot.gov/htm/2009/part3/part3a.htm"
SHS_PAVE = "https://mutcd.fhwa.dot.gov/SHSe/pavement.pdf"
AC5340 = "https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5340-1"
AC5300 = "https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5300-13"
AC2035 = "https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_20-35C.pdf"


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
            "storm-grate": 2, "hydrant-marker": 4, "word-block": 2}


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
