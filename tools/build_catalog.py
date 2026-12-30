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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fhwa_font import FhwaFont  # noqa: E402

FT = 0.3048
IN = 0.0254
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG_VERSION = "0.4.0"

# Real public-domain FHWA Standard Alphabets outlines (Barry Stock's "Highway Gothic Family FHWA"
# fonts, built from FHWA's own DXF vector data; Public Domain -- see docs/SOURCES.md). Series D is
# MUTCD 3B.11/3B.20's default word/symbol-marking alphabet; Series E (Modified) is the numeral style
# used on the FHWA M1-1 Interstate route shield, reused here for the pavement route-shield digits.
FONT_D = FhwaFont(os.path.join(ROOT, "assets", "fonts", "HighwayGothicFamilyD.otf"))
FONT_EMOD = FhwaFont(os.path.join(ROOT, "assets", "fonts", "HighwayGothicFamilyEMod.otf"))

MUTCD09 = "https://mutcd.fhwa.dot.gov/htm/2009/part3/part3b.htm"
MUTCD09A = "https://mutcd.fhwa.dot.gov/htm/2009/part3/part3a.htm"
MUTCD09D = "https://mutcd.fhwa.dot.gov/htm/2009/part3/part3d.htm"
MUTCD11 = "https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/Part3.pdf"
SHS_PAVE = "https://mutcd.fhwa.dot.gov/SHSe/pavement.pdf"
SHS_M11 = "https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/pdf/2024_SHS_Release_5-Guide_Signs.pdf"
AC5340 = "https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5340-1"
AC5300 = "https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5300-13"
AC2035 = "https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_20-35C.pdf"
AC5390 = "https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_150_5390_2D_Heliports.pdf"
AIM23 = "https://faa.gov/air_traffic/publications/atpubs/aip_html/chap2_section_3.html"
AC5340_PDF = "https://www.faa.gov/documentLibrary/media/Advisory_Circular/150-5340-1M-Chg-1-Airport-Markings.pdf"
FDOT_TEM = ("https://fdotwww.blob.core.windows.net/sitefinity/docs/default-source/traffic/trafficservices/studies/"
            "tem/tem-2023/chapter-4-markings.pdf")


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


# ---------------------------------------------------------------- real FHWA Standard Alphabet word markings
# 8 ft tall elongated letters (SHS ch. 10 pages 10-1..10-7 elongation/height proportions); the actual
# letterforms are now the real FHWA Standard Alphabets glyph outlines (fhwa_font.FhwaFont), extracted
# from the vendored, public-domain Barry Stock "Highway Gothic Family FHWA" font files -- not hand-drawn
# strokes or a schematic 7-segment digit treatment. See docs/SOURCES.md for sourcing and checksums.
#
# The vendored font digitizes FHWA's normal (sign) alphabet proportions. MUTCD 3B.11/SHS pavement markings
# use a specially "elongated" version of the same Standard Alphabet -- letters stretched tall and narrow
# (SHS pavement chapter pages 10-1..10-7) to counter the driver's oblique viewing angle. Our previous
# schematic alphabet cited a 2.33 ft wide / 8 ft tall letter from that SHS elongation (width:height =
# 0.29); WORD_ELONGATION_X applies a matching horizontal compression to the real font outlines (keeping
# their actual stroke/counter topology) so word markings get the correct cited pavement proportion instead
# of the font's normal sign-letter width. Cardinal/degree labels on the compass rose keep the font's
# un-squeezed proportions (elongate=1.0): those are single-glyph stencils on a rotating pad, not full word
# messages, and Lewis's photographed compass pads show normally-proportioned digits.
LH = 8.0
WORD_ELONGATION_X = 0.29 / (3203 / 4000)  # SHS elongated width:height (0.29) / Series D 'H' width:height


def glyph_to_geom(ch, font=FONT_D, height_ft=LH, elongate=1.0):
    """One glyph's real font outline, scaled to height_ft tall (by the font's own cap height) and squeezed
    horizontally by `elongate`, in meters, baseline at y=0, left sidebearing at x=0.
    Returns (geometry, advance_in_meters)."""
    poly, _ = font.glyph_polygon(ch)
    scale = (height_ft * FT) / font.cap_height
    g = affinity.scale(poly, scale * elongate, scale, origin=(0, 0))
    return g, font.advance_units(ch) * scale * elongate


def word(text, gap=0.0, font=FONT_D, height_ft=LH, elongate=WORD_ELONGATION_X):
    """A pavement word/number marking set in the real FHWA Standard Alphabet (font's own advance widths,
    which Barry Stock built on FHWA's percentage-of-character-width spacing rule), with gap as additional
    inter-letter tracking in feet on top of the font's own spacing (0 by default: the font's advance widths
    already encode the correct FHWA spacing), horizontally compressed by `elongate` to match the real
    MUTCD/SHS pavement-marking elongated-alphabet proportion (see module docstring above)."""
    parts = []
    x = 0.0
    for ch in text:
        if ch == " ":
            _, adv = glyph_to_geom("O", font, height_ft, elongate)  # space: borrow an 'O' advance, no geometry
            x += adv + gap * FT
            continue
        g, adv = glyph_to_geom(ch, font, height_ft, elongate)
        parts.append(affinity.translate(g, x, 0))
        x += adv + gap * FT
    return unary_union(parts) if parts else Polygon()


def word_lines(lines, gap=0.0, line_gap=2.0, font=FONT_D, height_ft=LH):
    """Stack several word() rows along y, nearest line first (MUTCD 2009 Section 3B.21 paragraph 02: a multi-line
    pavement word message reads in the direction of travel, first word nearest the road user)."""
    parts = []
    y = 0.0
    for text in lines:
        parts.append(affinity.translate(word(text, gap, font, height_ft), 0, y * FT))
        y += height_ft + line_gap
    return unary_union(parts)


# ---------------------------------------------------------------- symbols

def isa_symbol():
    """Open wheel, uninterrupted spine, angled footrest. Fit the SHS 10-22 envelope."""
    def line(*points):
        return stroke([(x/12,y/12) for x,y in points],2.23)
    figure=unary_union([disc(8.15/12,25.6/12,2.4/12),
                        line((7.1,25),(8.26,12.6),(16.8,12.6),(20.2,4.45),(24,5.85)),
                        line((8,16.7),(14.7,16.7)),
                        band(9/12,9/12,6.5/12,9/12,117,344,55)])
    return fit(figure,2,28/12,1,14/12)


def isa_background():
    inset=rect(4.5-0.52,4.5-0.52).buffer(.26*FT)
    outer=inset.buffer(3*IN)
    return tuple(affinity.translate(g,2.5*FT,2.5*FT) for g in (inset,outer.difference(inset)))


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


# ---------------------------------------------------------------- road and airport additions (0.3.0)

def hov_diamond(w_ft=2.5, h_ft=12.0, stroke_in=6.0):
    """Offset perpendicular to each side. Independent x/y shrinking tapers the paint."""
    outer = P([(0, h_ft/2), (w_ft/2, 0), (0, -h_ft/2), (-w_ft/2, 0)])
    inner = outer.buffer(-stroke_in * IN, join_style="mitre", mitre_limit=20)
    if inner.is_empty:
        raise ValueError("Diamond too narrow for this stroke")
    return outer.difference(inner)


def fit(g, w, h, x=0, y=0):
    """Fit a meter geometry into a centered target given in feet."""
    a, b, c, d = g.bounds
    g = affinity.translate(g, -(a+c)/2, -(b+d)/2)
    return affinity.translate(affinity.scale(g, w*FT/(c-a), h*FT/(d-b), origin=(0, 0)), x*FT, y*FT)


def route_shield(number, w_ft=None, h_ft=20.0, band_frac=13/48, interstate=False):
    """M1-1 inspired. Optional Interstate legend, constant-width divider."""
    number = str(number)
    if not number.isdecimal() or not 1 <= len(number) <= 3:
        raise ValueError("Specify one to three route digits")
    wide = len(number) == 3
    half = 15 if wide else 12
    shoulder = half - (1.55 if wide else 3.25)
    # Quadratic crown lobes and cubic flanks, normalized on a 24-unit sign.
    pts = []
    def curve(*controls):
        n = len(controls)-1
        for i in range(32):
            t = i/32
            pts.append(tuple(sum(math.comb(n,j)*t**j*(1-t)**(n-j)*p[k]
                                 for j,p in enumerate(controls)) for k in (0,1)))
    curve((0,24),(shoulder*.5,21.55),(shoulder,24))
    # Split the flank at the widest station to retain the rounded upper shoulder.
    curve((shoulder,24),(half-.46,21.8),(half,18.6),(half,15))
    curve((half,15),(half,7.8),(half*.61,1.12),(0,0))
    outer = P(pts + [(0,0)] + [(-x,y) for x,y in reversed(pts[1:])])
    # Offset AFTER stretching. The horizontal rule and perimeter have equal
    # physical width even on a highly elongated pavement installation.
    sx, sy = (w_ft or (6.25 if wide else 5))/(half*2), h_ft/24
    def stretch(g):
        return affinity.scale(g, sx, sy, origin=(0,0))
    outer = stretch(outer)
    border = 0.052  # 52 mm equal outline and divider on the pavement
    inner = outer.buffer(-border, join_style="mitre", mitre_limit=10)
    top = h_ft*(1-band_frac)*FT
    red = inner.intersection(box(-100,top+border/2,100,100))
    blue = inner.intersection(box(-100,-100,100,top-border/2))
    nums = stretch(fit(word(number,font=FONT_EMOD),[0,7,16,24][len(number)],
                       11.25 if not wide else 9.55,0,11.0 if not wide else 11.84))
    legends = [outer.difference(unary_union([blue,red])),nums]
    if interstate:
        legends.append(stretch(fit(word("INTERSTATE"),15.4,2.64,0,20.46)))
    return blue,red,unary_union(legends)


def yield_line_row(n=4, lane_w_ft=12.0, base_ft=2.0, height_ft=3.0):
    """A row of n shark-tooth yield triangles spanning one lane (MUTCD 2009 Section 3B.16 paragraph 09: base 12
    to 24 in, height 1.5 x base; evenly spaced across the lane, points toward approaching traffic). A single
    tooth is the existing yield-triangle item; this is the composed roadway 'yield line' placed just ahead of the
    dashed/solid yield line at a roundabout or yield-controlled entry, matching Lewis's 4-tooth row observation."""
    step = lane_w_ft / n
    parts = []
    for k in range(n):
        cx = (-lane_w_ft / 2 + (k + 0.5) * step) * FT
        parts.append(affinity.translate(P([(-base_ft / 2, height_ft / 2), (base_ft / 2, height_ft / 2),
                                            (0, -height_ft / 2)]), cx, 0))
    return unary_union(parts)


def bowed_through_arrow(total=12, head=3.75, bow_ft=1.3):
    """Straight entry, rightward avoidance and centered tangent exit. Feet."""
    neck = total-head+.4
    coords = [(0,0),(0,1.25)]
    for i in range(1,65):
        t = i/64
        coords.append((bow_ft*math.sin(math.pi*t)**2, 1.25+t*(neck-2.25)))
    shaft = stroke(coords+[(0,neck+.38)],12,join="round")
    return shaft.union(P([(0,total),(-1.5,total-head),(0,neck+.24),(1.5,total-head)]))


def bowed_through_left_arrow(total=12, head=3.75, bow_ft=1.3):
    return bowed_through_arrow(total,head,bow_ft).union(
        affinity.translate(turn_branch(4.65),bow_ft*FT,0))


def tdzm_bar(bar_len_ft=15.0, bar_w_ft=6.0):
    """One touchdown zone marking bar (FAA AC 150/5340-1M Change 1 (2020) paragraph 2.7.5: for a >=150 ft wide
    runway each bar is 75 ft long x 6 ft wide). Modeled at a representative 15 ft base length with a stretch_y
    parametric to the real 75 ft (the same stop-bar/parking-stall-line convention this catalog already uses for
    markings longer than the 20 m per-item size cap), since one grouping's full set of bars spans most of a
    runway's width (up to 116 ft / 35 m across both sides for the widest 3-bar grouping) and would not fit as a
    single fixed shape either way -- the placer lays out each bar individually at the positions below."""
    return box(-bar_w_ft / 2 * FT, 0, bar_w_ft / 2 * FT, bar_len_ft * FT)


def threshold_stripe(stripe_w_ft=5.75, base_len_ft=15.0):
    """One runway threshold stripe (FAA AC 150/5340-1M Change 1 (2020) paragraph 2.5 / Table 2-2: for a 150 ft
    wide runway, 8 stripes 5.75 ft wide and 150 ft long, 5.75 ft apart, symmetric about the centerline, starting
    20 ft past the threshold). Modeled at a representative 15 ft base length with stretch_y to the real 150 ft,
    same convention as tdzm_bar()."""
    return box(-stripe_w_ft / 2 * FT, 0, stripe_w_ft / 2 * FT, base_len_ft * FT)


def runway_designator_glyph(text, tall_ft=60.0):
    """One runway-designator glyph group (either the number, or the L/C/R letter) scaled to the FAA height (60
    ft numerals/letters per paragraph 2.3; the 63 ft 'Rule of 69' height for 6/9 is a presentation detail we skip
    since our schematic 7-segment digits do not have the extra-tall tips that rule compensates for). Returned as
    its own catalog item so the combined number+letter height stays under decals' 20 m per-item size cap; the
    renderer places the letter item a short, cited gap below the number item -- see runway-designator-* items."""
    scale = tall_ft / LH
    g = word(text, gap=0.0).intersection(box(-1000 * FT, 0, 1000 * FT, LH * FT))
    g = affinity.scale(g, scale, scale, origin=(0, 0))
    b = g.bounds
    return affinity.translate(g, -(b[0] + b[2]) / 2, -b[1])


def chevron_row(count, unit_w_ft=8.0):
    parts = [affinity.translate(chevron_unit(unit_w_ft), (i - (count - 1) / 2) * unit_w_ft * 1.3 * FT, 0)
             for i in range(count)]
    return unary_union(parts)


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


def _compass_rose_legacy_12pt(r_cardinal=30.0, r_intermediate=20.0, hub_r=1.5):
    """Original fixed 12-point compass rose (unchanged): 12 radial stripes every 30 degrees (AC 150/5300-13B
    Sec. 6.9, Figure 6-2). Kept byte-for-byte so the existing `compass-rose-12pt` catalog item never changes;
    the new parametric compass_rose() below is a separate, more general generator used for the new variants."""
    parts = [disc(0, 0, hub_r)]
    for k in range(12):
        ang = k * 30
        cardinal = (k % 3 == 0)
        parts.append(radial_spoke(ang, r_cardinal if cardinal else r_intermediate, 2.5 if cardinal else 1.5))
    return unary_union(parts)


# ---------------------------------------------------------------- parametric compass rose generator (0.4.0)
# Lewis has personally observed several real compass-calibration-pad variants at different airports; this
# generator supports all of them as options rather than hardcoding one look. AC 150/5300-13B Sec. 6.9 fixes
# only the 30-degree radial spacing convention and leaves pad diameter, point count, coloring, lettering and
# center treatment to the airport operator -- so every option below is a real, observed design choice, not a
# standards violation, and is documented per concrete variant in docs/CATALOG.md.
COMPASS_BEARINGS = {
    "primary": [("N", 0), ("E", 90), ("S", 180), ("W", 270)],
    "ordinal": [("NE", 45), ("SE", 135), ("SW", 225), ("NW", 315)],
    "secondary": [("NNE", 22.5), ("ENE", 67.5), ("ESE", 112.5), ("SSE", 157.5),
                  ("SSW", 202.5), ("WSW", 247.5), ("WNW", 292.5), ("NNW", 337.5)],
    "tertiary": [(None, 11.25 + 22.5 * i) for i in range(16)],
}


def _bearing_to_math_deg(bearing_deg):
    """Compass bearing (0 = N, clockwise) -> math angle (degrees CCW from +x), with our +y axis as north,
    matching this item's own 'y forward' axis convention used throughout build_catalog.py."""
    return (90 - bearing_deg) % 360


def _tiered_spoke(bearing_deg, r0_ft, r1_ft, base_w_ft):
    """A spoke that starts at radius r0_ft (not necessarily the center) and tapers to a point at r1_ft,
    at the given compass bearing -- the primitive behind the tiered ring structure (option d)."""
    ang = math.radians(_bearing_to_math_deg(bearing_deg))
    dx, dy = math.cos(ang), math.sin(ang)
    px, py = -dy, dx
    bw = base_w_ft / 2
    base = (dx * r0_ft, dy * r0_ft)
    tip = (dx * r1_ft, dy * r1_ft)
    return P([(base[0] + px * bw, base[1] + py * bw), tip, (base[0] - px * bw, base[1] - py * bw)])


def _radial_label(bearing_deg, text, radius_ft, height_ft, font=FONT_D, elongate=1.0):
    """A word/number stencilled at a given radius along a compass bearing, oriented so its 'up' points
    radially outward -- reads correctly to someone approaching the pad from that bearing (used for both
    cardinal letters, option b, and heading-degree labels, option f)."""
    g = word(text, font=font, height_ft=height_ft, elongate=elongate)
    b = g.bounds
    g = affinity.translate(g, -(b[0] + b[2]) / 2, -b[1])          # center horizontally, baseline at y=0
    ang = _bearing_to_math_deg(bearing_deg)
    g = affinity.rotate(g, ang - 90, origin=(0, 0))
    pos = (radius_ft * math.cos(math.radians(ang)) * FT, radius_ft * math.sin(math.radians(ang)) * FT)
    return affinity.translate(g, pos[0], pos[1])


def _corner_marker(bearing_deg, radius_ft, size_ft, shape="square"):
    """A small marker (square or diamond) at a spike tip (option e)."""
    ang = math.radians(_bearing_to_math_deg(bearing_deg))
    cx, cy = radius_ft * math.cos(ang), radius_ft * math.sin(ang)
    h = size_ft / 2
    if shape == "diamond":
        pts = [(cx, cy + h), (cx + h, cy), (cx, cy - h), (cx - h, cy)]
    else:
        pts = [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
    return P(pts)


def compass_rose(points=16, hub_r_ft=1.5, base_ring_r_ft=5.0, tier_radii_ft=None, tier_widths_ft=None,
                  alternate_paint=True, cardinal_labels="none", label_height_ft=2.5, center_style="solid",
                  center_id_text=None, two_tone_colors=("faa_yellow", "mutcd_white"), corner_markers=False,
                  corner_marker_shape="square", corner_marker_size_ft=1.0, degree_labels=False,
                  degree_label_height_ft=2.0, degree_label_font=FONT_EMOD):
    """Parametric compass-calibration-pad rose generator. Returns a list of (geometry, color, material)
    layers (like items()'s per-item layer list), so each catalog variant just calls this with different
    options instead of a new hardcoded shape.

    points: 4 (N/E/S/W only), 8 (+ ordinals NE/SE/SW/NW), 16 (+ secondary NNE/ENE/...), or 32 (+16 more
        unlabeled fill-in spikes) -- which named compass-point tiers are drawn.
    hub_r_ft: radius of the solid center hub circle.
    base_ring_r_ft: outer radius of the solid painted ring the spikes rise from (option a); hub_r_ft to
        base_ring_r_ft is solid faa_yellow.
    tier_radii_ft: {"primary": (start, tip), "ordinal": (start, tip), "secondary": (start, tip),
        "tertiary": (start, tip)} -- per-tier start/tip radii (option d's two-tier/multi-tier ring
        structure: each tier can start from its own boundary radius, not all from the center). Defaults
        grow the pad from base_ring_r_ft outward, longest for primary, shortest for secondary/tertiary.
    alternate_paint: option a -- alternate painted (faa_yellow) vs. unpainted/bare-pavement (no geometry,
        so the base texture shows through) spikes, by angular order around the full set of drawn points.
    cardinal_labels: "none" | "north" (an N stencil at the north point only) | "all" (N/E/S/W) -- option b.
    center_style: "solid" (one painted disc, default) | "hollow" (an outlined ring with bare pavement
        inside, optionally carrying center_id_text) | "two_tone" (the hub split into two colors) -- option c.
    corner_markers: option e -- a black square/diamond at every drawn spike's outer tip.
    degree_labels: option f -- a 3-digit heading stencilled at every tip, in the real FHWA pavement
        numeral font (Series E Modified), oriented to read correctly approaching from that bearing.
    """
    tiers = ["primary"]
    if points >= 8:
        tiers.append("ordinal")
    if points >= 16:
        tiers.append("secondary")
    if points >= 32:
        tiers.append("tertiary")

    default_radii = {"primary": (base_ring_r_ft, 22.0), "ordinal": (base_ring_r_ft + 3.0, 18.0),
                      "secondary": (base_ring_r_ft + 6.0, 14.0), "tertiary": (base_ring_r_ft + 6.0, 12.0)}
    default_widths = {"primary": 2.5, "ordinal": 1.8, "secondary": 1.2, "tertiary": 0.9}
    radii = {**default_radii, **(tier_radii_ft or {})}
    widths = {**default_widths, **(tier_widths_ft or {})}

    all_points = []       # (bearing_deg, label_or_None, tier)
    for tier in tiers:
        for label, bearing in COMPASS_BEARINGS[tier]:
            all_points.append((bearing, label, tier))
    all_points.sort(key=lambda t: t[0])

    painted, bare_count = [], 0
    for i, (bearing, label, tier) in enumerate(all_points):
        r0, r1 = radii[tier]
        if alternate_paint and i % 2 == 1:
            bare_count += 1
            continue
        painted.append(_tiered_spoke(bearing, r0, r1, widths[tier]))

    base_ring = ring(0, 0, base_ring_r_ft, hub_r_ft)
    yellow_parts = [base_ring] + painted
    layers = []

    if center_style == "solid":
        yellow_parts.append(disc(0, 0, hub_r_ft))
        layers.append((unary_union(yellow_parts), "faa_yellow", "paint"))
    elif center_style == "hollow":
        hub_ring_w = max(0.3, hub_r_ft * 0.15)
        yellow_parts.append(ring(0, 0, hub_r_ft, hub_r_ft - hub_ring_w))
        layers.append((unary_union(yellow_parts), "faa_yellow", "paint"))
        if center_id_text:
            label_h = hub_r_ft * 1.1
            legend = affinity.scale(word(center_id_text, font=FONT_D, height_ft=label_h, elongate=1.0),
                                     1, 1, origin=(0, 0))
            lb = legend.bounds
            legend = affinity.translate(legend, -(lb[0] + lb[2]) / 2, -(lb[1] + lb[3]) / 2)
            legend = legend.intersection(disc(0, 0, hub_r_ft - hub_ring_w))
            layers.append((legend, "mutcd_white", "paint"))
    elif center_style == "two_tone":
        top = disc(0, 0, hub_r_ft).intersection(box(-1e4, 0, 1e4, 1e4))
        bottom = disc(0, 0, hub_r_ft).difference(top)
        layers.append((unary_union(yellow_parts + [top]), two_tone_colors[0], "paint"))
        layers.append((bottom, two_tone_colors[1], "paint"))
    else:
        raise ValueError(f"unknown center_style {center_style!r}")

    if cardinal_labels in ("north", "all"):
        wanted = [("N", 0)] if cardinal_labels == "north" else COMPASS_BEARINGS["primary"]
        label_parts = []
        for label, bearing in wanted:
            r0, r1 = radii["primary"]
            label_parts.append(_radial_label(bearing, label, r1 + label_height_ft * 0.8, label_height_ft))
        layers.append((unary_union(label_parts), "mutcd_white", "paint"))

    if corner_markers:
        marks = [_corner_marker(bearing, radii[tier][1], corner_marker_size_ft, corner_marker_shape)
                 for bearing, label, tier in all_points]
        layers.append((unary_union(marks), "black", "paint"))

    if degree_labels:
        deg_parts = []
        for bearing, label, tier in all_points:
            r0, r1 = radii[tier]
            text = f"{round(bearing) % 360:03d}"
            deg_parts.append(_radial_label(bearing, text, r1 + degree_label_height_ft * 0.9,
                                            degree_label_height_ft, font=degree_label_font, elongate=1.0))
        layers.append((unary_union(deg_parts), "mutcd_white", "paint"))

    return layers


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
        "bike_green": {"srgb": [30,131,83], "note": note},
        "mutcd_white": {"srgb": [236, 236, 230], "note": note},
        "mutcd_yellow": {"srgb": [232, 178, 32], "note": note},
        "mutcd_blue": {"srgb": [20, 82, 160], "note": note},
        "faa_yellow": {"srgb": [232, 178, 32], "note": "Airport yellow (AC 150/5340-1M ch. 1 refers to Federal Standard "
                                                     "595 color 33538); sRGB here is approximate."},
        "black": {"srgb": [22, 22, 22], "note": "Contrast outline / black paint."},
        "iron": {"srgb": [64, 62, 60], "note": "Cast iron, weathered; approximate."},
        "concrete": {"srgb": [168, 166, 158], "note": "Precast concrete; approximate."},
        "shield_red": {"srgb": [178, 34, 52], "note": "Interstate-shield red used for the pavement route-shield "
                                                      "marking's top band; approximate FHWA sign-red display value, "
                                                      "not a pavement-marking retroreflective color governed by "
                                                      "23 CFR 655."},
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


# Simulation layouts. Dimensions in feet until the final Shapely transform.
def rect(w, h, x=0, y=0):
    return box((x-w/2)*FT, (y-h/2)*FT, (x+w/2)*FT, (y+h/2)*FT)


def frame(w, h, width=1/3):
    return rect(w,h).difference(rect(w-2*width,h-2*width))


def diagonal_zone(w, h, spacing=2, reverse=False, cross=False):
    stripes = []
    d = w+h
    for i in range(-int(d/spacing), int(d/spacing)+1):
        x = i*spacing
        stripes.append(stroke([(x-d,-d),(x+d,d)],4))
    g = unary_union(stripes).intersection(rect(w,h))
    if cross:
        g = g.union(mirror_x(g))
    return frame(w,h).union(mirror_x(g) if reverse else g)


WHITE, YELLOW, RED = "mutcd_white", "mutcd_yellow", "shield_red"


def pad_design(hospital=False, square=False, diameter=36, dashed=True, circle=True, heading=0):
    """Independently paintable layers, clear of the centered H."""
    d = diameter
    perimeter = frame(d,d,1) if square else ring(0,0,d/2,d/2-1,128)
    layers = [(perimeter, WHITE)]
    if dashed:
        r = .705*d
        edge = unary_union([band(0,0,r-1,r,i*15,i*15+7,6) for i in range(24)])
        if square:
            bars = unary_union([rect(.125*r,1,(i+.5)*.25*r,r-.5) for i in range(-4,4)])
            edge = unary_union([affinity.rotate(bars,a,origin=(0,0)) for a in range(0,360,90)])
        layers.append((edge,WHITE))
    if circle:
        layers.append((ring(0,0,.324*d,.29*d,128),"faa_yellow"))
    if hospital:
        layers.append((plus_cross(.49*d,.207*d),WHITE))
    layers.append((heliport_h(.178*d if hospital else .345*d, .112*d if hospital else .215*d,
                              d*(.35 if hospital else .63)), RED if hospital else WHITE))
    return [(affinity.rotate(g,-heading,origin=(0,0)),c,"paint") for g,c in layers]


def rose_design(points=16, diameter=56, dial=True, split=True, ticks=72, heading=0):
    """Faceted rose or survey-style bearing dial. North is positive y at 0 degrees."""
    if points not in (4,8,12,16,24,32) or ticks not in (0,36,72,180,360):
        raise ValueError("Unsupported point or tick count")
    groups = {"faa_yellow":[ring(0,0,27.9,27.6,192),ring(0,0,2.1,1.6)],WHITE:[]}
    for i in range(points):
        a = 360*i/points
        primary = i % (points//4) == 0
        length = 20 if primary else (16 if i%2==0 else 12)
        width = min(2.2,14/points)*(1 if primary else .8)
        if dial:
            blade = rect(.56 if primary else .29,length-2.1,0,(length+2.1)/2)
            groups["faa_yellow"].append(affinity.rotate(blade,-a,origin=(0,0)))
        else:
            for side in (-1,1):
                half = P([(0,2),(side*width,6),(0,length)])
                groups[WHITE if split and side==1 else "faa_yellow"].append(
                    affinity.rotate(half,-a,origin=(0,0)))
    for i in range(ticks):
        major = (36*i)%ticks==0
        tick = rect(.20 if major else .10, 2 if major else .93,0,26.5 if major else 27)
        groups["faa_yellow"].append(affinity.rotate(tick,-360*i/ticks,origin=(0,0)))
    count = 12 if dial else 4
    for i in range(count):
        a = 360*i/count
        label = f"{int(a):03d}" if dial else "NESW"[i]
        groups[WHITE].append(affinity.rotate(fit(word(label),5.3 if dial else 2.1,2.95,0,22.75),
                                            -a,origin=(0,0)))
    return [(affinity.rotate(affinity.scale(unary_union(parts),diameter/56,diameter/56,
             origin=(0,0)),-heading,origin=(0,0)),color,"paint") for color,parts in groups.items()]


def extra_items(add):
    def put(key, layers, category="parking", note="Illustrative local layout, adjustable to site."):
        add(dict(id=key,name=key.replace("-"," ").capitalize(),category=category,
                 tags=key.split("-"), approximate=True, variants=[],dims_note=note,
                 source=src("AvioWeave simulator design",note,"")),layers)

    def single(name, geom, c=WHITE, category="parking"):
        put(name,[(geom,c,"paint")],category)

    def road(id,g,c=WHITE):
        single(id,g,c,"marking")

    for key,pts in {"corner-l":[(0,3),(0,0),(3,0)],"corner-l-mirror":[(0,3),(0,0),(-3,0)],
                    "stall-t":[(-3,0),(3,0)],"stall-plus":[(-3,0),(3,0)]}.items():
        geom = stroke(pts,4)
        if "stall" in key:
            geom = geom.union(stroke([(0,-3),(0,3 if key.endswith("plus") else 0)],4))
        single("parking-"+key,geom)
    single("parking-box",frame(9,18))
    single("parking-open",stroke([(-4.5,-9),(-4.5,9),(4.5,9),(4.5,-9)],4))
    single("parking-end-corners",unary_union([
        stroke([(x*4.5,y*6),(x*4.5,y*9),(x*2,y*9)],4) for x in [-1,1] for y in [-1,1]]))
    for key,w,c,rev,double in [("access-aisle",5,"mutcd_blue",False,False),
        ("access-aisle-wide",8,WHITE,True,False),("no-parking-yellow",9,YELLOW,False,False),
        ("no-parking-cross",9,YELLOW,False,True),("fire-lane-hatch",8,RED,True,False)]:
        single(key,diagonal_zone(w,18,2.7,rev,double),c)
    put("parking-accessible",[(frame(9,18),"mutcd_blue","paint"),(rect(5,5,0,3),"mutcd_blue","paint"),
                              (fit(isa_symbol(),3.3,3.85,0,3),WHITE,"paint")])
    put("fire-lane",[(rect(24,1.3),RED,"paint"),(fit(word("FIRE LANE  NO PARKING"),21,.8),WHITE,"paint")])
    for key,text in [("no-parking","NO PARKING"),("loading","LOADING"),("van","VAN"),("reserved","RESERVED")]:
        single("parking-"+key,fit(word(text),7.35,1.46))
    bolt=P([(.4,2),(-.9,-.15),(-.05,-.15),(-.46,-2),(.99,.27),(.16,.27)])
    put("parking-ev",[(rect(5,5),"bike_green","paint"),(bolt,WHITE,"paint")])
    for code in ("495", "66"):
        put("route-shield-"+code+"-legend",
            [(g,c,"thermoplastic") for g,c in zip(route_shield(code,h_ft=20 if len(code)==3 else 15,
                interstate=True),("mutcd_blue",RED,WHITE))],"marking")
    road("hov-diamond-wide",hov_diamond(3.5,13))
    road("arrow-roundabout-through",bowed_through_arrow(14,4.3,1.63))
    road("arrow-roundabout-through-left",bowed_through_left_arrow(14,4.3,1.63))
    road("arrow-roundabout-through-right",bowed_through_arrow(14,4.3,1.63).union(
        affinity.translate(mirror_x(turn_branch(2.2)),.25*FT,0)))
    road("arrow-roundabout-island",bowed_through_left_arrow(14,4.3,1.63).union(
        affinity.scale(disc(-.48,5.25,.67),1,1.64)))
    road("arrow-wrong-way",stroke([(0,0),(0,15)],8).union(stroke([(-2,8),(0,15),(2,8)],6)))
    for hand,sign in (("left",1),("right",-1)):
        road("arrow-merge-"+hand,affinity.scale(P([(0,0),(1,0),(-1,7),(.32,6.6),(-3.4,12),
             (-3.35,5.7),(-2,6.3)]),sign,1,origin=(0,0)))
    road("bike-sharrow",unary_union([fit(bike_symbol(),3.5,5),stroke([(-2,3),(0,4.4),(2,3)],7),
                                    stroke([(-2,5),(0,6.4),(2,5)],7)]))
    put("bike-green-panel",[(rect(5,9),"bike_green","paint"),(fit(bike_symbol(),3.7,6),WHITE,"paint")],"marking")
    road("crosswalk-ladder",unary_union([rect(28,1,0,y) for y in (-5,5)]+
         [rect(1.8,10,x,0) for x in range(-12,13,4)]))
    road("rail-crossing-rxr",unary_union([stroke([(-2.1,-8),(2.1,8)],12),stroke([(2.1,-8),(-2.1,8)],12),
         fit(word("R"),1.6,5.5,-3.18),fit(word("R"),1.6,5.5,3.18)]))
    road("speed-hump-teeth",unary_union([P([(x-1.2,0),(x+1.2,0),(x,5)]) for x in (-3,0,3)]))
    road("keep-clear-box",diagonal_zone(18,18,6,cross=True),YELLOW)
    for text in ("EAST","SCHOOL","SLOW","BUS","YIELD","AHEAD","HOV","MERGE","EXIT","TO"):
        road("word-"+text.lower(),fit(word(text),min(len(text)*1.8,9),8))
    for code in ("55","7"):
        put("route-circle-"+code,[(disc(0,0,2.6,100),WHITE,"paint"),
            (fit(word(code),min(len(code)*1.65,3.7),2.4),"black","paint")],"marking")
    for number in ("11","17","50","340","522"):
        # Independent curved U.S.-route badge. Crown dips, two waists, rolled bottom.
        path=[]
        def cubic(a,b,c,d):
            for i in range(25):
                t=i/25
                path.append(tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k]
                                  for k in range(2)))
        cubic((0,12),(1,11.25),(2.25,11.1),(3.45,12))
        cubic((3.45,12),(4,11.25),(4.5,10),(5,9.45))
        cubic((5,9.45),(3.65,7.9),(5.1,6.92),(5,4.25))
        cubic((5,4.25),(4.85,.6),(1.2,2),(0,0))
        wide=len(number)==3
        silhouette=fit(P(path+[(0,0)]+[(-x,y) for x,y in reversed(path[1:])]),6.25 if wide else 5,12)
        put("route-us-"+number,[(silhouette,WHITE,"thermoplastic"),
            (fit(word(number),4.1 if wide else 3.2,5.4,.0,.25),"black","thermoplastic")],"marking")
    for key,params in {"hospital":dict(hospital=True),"hospital-square":dict(hospital=True,square=True),
        "rooftop":dict(hospital=True,dashed=False,circle=False),"civil-square":dict(square=True),
        "civil-ring":dict(dashed=False),"civil-minimal":dict(dashed=False,circle=False)}.items():
        put("helipad-"+key,pad_design(**params),"airport","Visual preset inspired by FAA AC 150/5390-2D, not a construction drawing.")
    for n in (4,8,12,16,24,32):
        put(f"rose-faceted-{n}",rose_design(n,dial=False),"airport")
    for n in (12,24):
        put(f"rose-bearing-{n}",rose_design(n),"airport")
    single("apron-stop-t",rect(10,.5).union(rect(.5,10,0,-5)),"faa_yellow","airport")
    single("runway-closed-x",unary_union([stroke([(-8,-8),(8,8)],28),stroke([(-8,8),(8,-8)],28)]),YELLOW,"airport")
    single("runway-displaced-arrow",stroke([(0,0),(0,40)],12).union(stroke([(-5,26),(0,40),(5,26)],12)),WHITE,"airport")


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
        [(unary_union([affinity.translate(box(0, 0, 2.33 * FT, LH * FT).difference(
            box(2 * (10 / 24) * FT, 2 * (10 / 24) * FT, (2.33 - 2 * (10 / 24)) * FT, (LH - 2 * (10 / 24)) * FT)).union(
            box(0, (LH / 2 - 10 / 24) * FT, 2.33 * FT, (LH / 2 + 10 / 24) * FT)), k * (2.33 + 0.6) * FT, 0)
            for k in range(4)]),
          "mutcd_white", "worn_paint")])
    sym_bg, sym_border = isa_background()
    isa = isa_symbol()
    add(dict(id="isa-symbol", name="Accessible parking symbol (ISA)", category="parking", tags=["symbol", "ada"],
             source=src("FHWA MUTCD 2009 Edition + SHS", "Section 3B.20 paragraph 18, Figure 3B-22; SHS page 10-22: "
                        "symbol 28 x 24 in, simplified stroke (special size 41 x 36 in, 4 in stroke)", MUTCD09),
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
    rose = _compass_rose_legacy_12pt()
    add(dict(id="compass-rose-12pt", name="Compass calibration pad rose (12 point)", category="airport",
             tags=["compass-rose", "apron", "calibration-pad"],
             source=src("FAA AC 150/5300-13B Airport Design (Change 1, 2024)",
                        "Section 6.9 and Figure 6-2: compass calibration pad with radial markings every 30 degrees "
                        "(labeled MN, 030, 060...330 -- 12 radials total); pad diameter and radial color/width are "
                        "not fixed, left to the design helicopter/aircraft and the airport operator", AC5300),
             approximate=True,
             dims_note="60 ft across the 4 longer cardinal radials, 40 ft across the 8 shorter intermediate ones: "
                       "our own proportions for the aerial look, not specified by the AC (which leaves pad size to "
                       "the user aircraft). Matches the faint star-shaped mark on the pilot airport's apron. Kept "
                       "unchanged (built by the original fixed-shape function) alongside the new parametric "
                       "compass_rose() generator below -- see compass-rose-tiedown-apron for the same design "
                       "reproduced through the new generator, and docs/CATALOG.md for the other variants.",
             variants=[]),
        [(rose, "faa_yellow", "paint")])

    rose_src = src("FAA AC 150/5300-13B Airport Design (Change 1, 2024)",
                    "Section 6.9 and Figure 6-2: compass calibration pad with radial markings every 30 degrees; "
                    "pad diameter, point count, coloring, lettering and center treatment are left to the design "
                    "aircraft and the airport operator -- every option below is Lewis's own direct observation "
                    "of a real variant, documented per item in docs/CATALOG.md", AC5300)
    add(dict(id="compass-rose-tiedown-apron", name="Compass rose, tie-down apron (parametric parity check)",
             category="airport", tags=["compass-rose", "apron", "calibration-pad"], source=rose_src,
             approximate=True,
             dims_note="The same 12-point/30-degree design as compass-rose-12pt, reproduced through the new "
                       "parametric compass_rose() generator (points=12 isn't one of its named tiers, so this "
                       "variant calls the legacy builder directly) to confirm the original tie-down-apron look "
                       "the generator now extends is still reachable as a named, documented catalog item.",
             variants=[]),
        [(_compass_rose_legacy_12pt(), "faa_yellow", "paint")])

    add(dict(id="compass-rose-spike-paint-bare-16pt", name="Compass rose, 16-point tiered alternating paint/bare",
             category="airport", tags=["compass-rose", "apron", "calibration-pad", "16-point"], source=rose_src,
             approximate=True,
             dims_note="points=16: primary N/E/S/W spikes rise from the painted base ring (5-22 ft radius), "
                       "ordinal NE/SE/SW/NW spikes start from their own ring boundary further out (8-18 ft), and "
                       "the 8 secondary (NNE/ENE/...) spikes start from a second, larger ring boundary (11-14 ft) "
                       "-- the tiered ring structure Lewis described. alternate_paint=True skips every other spike "
                       "in angular order (no geometry = bare pavement shows through) instead of painting all of "
                       "them, matching his alternating painted/unpainted spike observation. Solid painted center.",
             variants=[]),
        compass_rose(points=16, alternate_paint=True, cardinal_labels="none", center_style="solid"))

    add(dict(id="compass-rose-cardinal-letters-8pt", name="Compass rose, 8-point with N/E/S/W letters",
             category="airport", tags=["compass-rose", "apron", "calibration-pad", "cardinal-letters"],
             source=rose_src, approximate=True,
             dims_note="points=8 (primary + ordinal tiers), alternating painted/bare spikes, and all four "
                       "cardinal letters N/E/S/W stencilled just beyond their spike tips in the real FHWA "
                       "Standard Alphabet (Series D), each oriented so it reads correctly approaching from that "
                       "direction -- Lewis's 'all four cardinal letters' variant, not just a bare MN at the top.",
             variants=[]),
        compass_rose(points=8, alternate_paint=True, cardinal_labels="all", center_style="solid"))

    add(dict(id="compass-rose-hollow-id-apron", name="Compass rose, hollow center with airport ID + corner markers",
             category="airport", tags=["compass-rose", "apron", "calibration-pad", "corner-marker"],
             source=rose_src, approximate=True,
             dims_note="points=4 (primary only), solid painted spikes (no alternation), a hollow/outlined center "
                       "ring with the airport identifier ('FRR') stencilled inside in the real FHWA font instead "
                       "of a solid filled disc, and a black diamond corner marker at each of the 4 spike tips -- "
                       "Lewis's hollow-center-with-custom-design-inside plus corner-marker observations.",
             variants=[]),
        compass_rose(points=4, alternate_paint=False, cardinal_labels="none", center_style="hollow",
                     center_id_text="FRR", corner_markers=True, corner_marker_shape="diamond"))

    add(dict(id="compass-rose-degree-calibration-pad", name="Compass rose, 16-point with oriented heading labels",
             category="airport", tags=["compass-rose", "apron", "calibration-pad", "degree-labels"],
             source=rose_src, approximate=True,
             dims_note="points=16, alternating painted/bare spikes, a two-tone (yellow/white) painted center, "
                       "square black corner markers at every tip, and a 3-digit heading number (000, 023, 045...) "
                       "stencilled at every spike tip in the real FHWA pavement numeral font (Series E Modified), "
                       "oriented so each number reads correctly to an aircraft approaching along that bearing -- "
                       "Lewis's full calibration-pad heading-label observation, combined with the two-tone center "
                       "and corner-marker variants in one pad.",
             variants=[]),
        compass_rose(points=16, alternate_paint=True, cardinal_labels="none", center_style="two_tone",
                     corner_markers=True, corner_marker_shape="square", degree_labels=True))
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
    add(dict(id="helipad-standard", name="Helipad, civil H with perimeter and touchdown circle",
             category="airport",tags=["helipad","heliport","tlof"],
             source=src("FAA AC 150/5390-2D", "Chapter 4 marking concepts", AC5390),approximate=True,
             dims_note="Representative civilian layout, centered H. Use helipad-hospital for a red H on white cross.",
             variants=[]), pad_design())
    D = 30.0
    tlof = ring(0,0,D/2,D/2-1)
    cross = plus_cross(16,3)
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

    # ---- road markings, batch 2 (0.3.0): express lanes, HOV, route shields, Nutley St 'peanut' roundabout
    add(dict(id="word-express-lanes", name="Word marking EXPRESS / LANES (two-line)", category="marking",
             tags=["word", "two-line", "express-lanes"],
             source=src("FHWA MUTCD 2009 Edition + SHS", "Section 3B.20 paragraph 05; paragraph 14 allows a "
                        "multi-line word message, reading in the direction of travel with the first word nearest "
                        "the road user (restated as 3B.21 paragraph 02 in the 11th Edition); SHS pages 10-1..10-7 "
                        "for the elongated alphabet", MUTCD09),
             dims_note="8 ft letters per line, two lines (EXPRESS nearest the driver, LANES beyond it), same "
                       "simplified block letters as word-stop/word-only. word_lines() in tools/build_catalog.py "
                       "now supports any number of stacked lines; word() alone still gives a single line.",
             variants=[]),
        [(word_lines(["EXPRESS", "LANES"]), "mutcd_white", "thermoplastic")])
    add(dict(id="word-north", name="Word marking NORTH", category="marking", tags=["word", "direction"],
             source=src("FHWA MUTCD 11th Edition (2023) + state DOT guidance", "Section 3B.22 paragraph 03 "
                        "(pavement route-shield markings) plus cardinal-direction word markings placed downstream "
                        "of the shield per state engineering manuals, e.g. Florida TEM Sec. 4.2.3/4.2.4 and Texas "
                        "TMUTCD Sec. 3B.22: messages TO, LEFT, RIGHT, NORTH, SOUTH follow the route shield, each "
                        "40-80 ft apart", FDOT_TEM),
             dims_note="8 ft letters, same block alphabet; third element of the 'TO 495 NORTH ONLY' sequence "
                       "(shield, direction word, ONLY word) painted as 3 separate markings along the lane.",
             variants=[]),
        [(word("NORTH"), "mutcd_white", "thermoplastic")])
    add(dict(id="word-south", name="Word marking SOUTH", category="marking", tags=["word", "direction"],
             source=src("FHWA MUTCD 11th Edition (2023) + state DOT guidance", "Same basis as word-north",
                        FDOT_TEM),
             dims_note="8 ft letters, same block alphabet.", variants=[]),
        [(word("SOUTH"), "mutcd_white", "thermoplastic")])
    add(dict(id="word-west", name="Word marking WEST", category="marking", tags=["word", "direction"],
             source=src("FHWA MUTCD 11th Edition (2023) + state DOT guidance", "Same basis as word-north; used in "
                        "the '66 WEST ONLY' sequence observed near the Nutley St 'peanut' interchange "
                        "(I-66/Route 243, Vienna/Tysons, VA)", FDOT_TEM),
             dims_note="8 ft letters, same block alphabet.", variants=[]),
        [(word("WEST"), "mutcd_white", "thermoplastic")])
    for number in ("495", "66", "81", "95", "64", "270", "395", "295", "75"):
        length = 20 if len(number)==3 else 15
        add(dict(id="route-shield-"+number, name="Interstate "+number+" pavement shield",
                 category="marking", tags=["route-shield","guide","interstate"],
                 source=src("FHWA Standard Highway Signs 2024, Release 5", "M1-1 sheets 1 and 2",SHS_M11),
                 approximate=True, dims_note="Curved M1-1 interpretation stretched for pavement. "
                 "The FHWA alphabet is fitted in the unstretched sign plane.", variants=[]),
            [(g,c,"thermoplastic") for g,c in zip(route_shield(number,h_ft=length),
             ("mutcd_blue","shield_red","mutcd_white"))])
    add(dict(id="hov-diamond", name="HOV lane diamond symbol", category="marking", tags=["hov", "symbol", "diamond"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3D.01 paragraph 02.A: the preferential lane-use "
                        "marking for HOV lanes shall consist of white lines formed in a diamond shape symbol (or "
                        "the word message HOV); diamond at least 2.5 ft wide and 12 ft long, lines at least 6 in "
                        "wide", MUTCD09D),
             dims_note="2.5 x 12 ft outline diamond, 6 in constant normal offset; drawn hollow (lines forming "
                       "the diamond), matching the standard appearance, not a filled diamond.", variants=[]),
        [(hov_diamond(), "mutcd_white", "thermoplastic")])
    add(dict(id="lane-restriction-arrow-only-combo", name="Lane-restriction combo: arrow + ONLY (documentation)",
             category="marking", tags=["documentation", "combo", "arrow", "word"],
             source=src("FHWA MUTCD 11th Edition (2023)", "Section 3B.21 paragraph 04/Option 05: ONLY word "
                        "markings should supplement lane-use arrow markings in mandatory turn lanes, in addition "
                        "to the required arrow; the arrow and the ONLY word are two separate pavement markings "
                        "placed in sequence in the lane (e.g. arrow-left then word-only), not a single combined "
                        "symbol", MUTCD11),
             approximate=True,
             dims_note="No new shape: this entry documents the layout convention (place an existing arrow-* item, "
                       "then the existing word-only item, further along the same lane) so a detector/placer does "
                       "not invent a fused arrow+ONLY glyph.", variants=[]),
        [(box(0, 0, 0.1, 0.1), "mutcd_white", "thermoplastic")])
    add(dict(id="yield-line-row-4", name="Yield line, 4-tooth row across one lane", category="marking",
             tags=["yield", "shark-teeth", "roundabout", "transverse"],
             source=src("FHWA MUTCD 2009 Edition", "Section 3B.16 paragraph 09: yield-line shark's-tooth "
                        "triangles, base 12-24 in, height 1.5x base, spaced evenly across the approach and "
                        "pointing toward approaching traffic, placed in advance of a dashed yield line -- matches "
                        "the 4-triangle row Lewis observed at Nutley St 'peanut' roundabout entries", MUTCD09),
             dims_note="4 teeth evenly spaced across one 12 ft lane (our choice of lane width and count to match "
                       "the observed row; yield-triangle is the existing single-tooth item this composes).",
             parametric={"repeat_x": "lane width"}, variants=[]),
        [(yield_line_row(), "mutcd_white", "thermoplastic")])
    add(dict(id="arrow-through-bowed-local", name="Lane-use arrow, through (bowed stalk, local variant)",
             category="marking", tags=["arrow", "lane-use", "local", "non-standard"],
             source=src("Local observation (Nutley St 'peanut' roundabout approach, Vienna/Tysons, VA)",
                        "A deliberately bowed/curved shaft on an otherwise standard MUTCD through arrow "
                        "(arrow-through), used as a traffic-calming/attention cue ahead of the unusual roundabout "
                        "entry; not a MUTCD-standard arrow shape -- same non-standard-but-real disclosure as the "
                        "Festival of Leaves oak leaf marker (0.2.0 batch)", ""),
             approximate=True,
             dims_note="12 ft local curved stem, with a straight entry and 1.3 ft offset from "
                       "centerline at mid-length, straightening back out under the arrowhead.", variants=[]),
        [(bowed_through_arrow(), "mutcd_white", "paint")])
    add(dict(id="arrow-through-left-bowed-local", name="Lane-use arrow, through+left (bowed stalk, local variant)",
             category="marking", tags=["arrow", "lane-use", "combo", "local", "non-standard"],
             source=src("Local observation (Nutley St 'peanut' roundabout approach, Vienna/Tysons, VA)",
                        "arrow-through-bowed-local plus a standard MUTCD left-turn branch off the same bowed "
                        "shaft, showing both the straight-ahead and left-turn options on one painted marking; not "
                        "a MUTCD-standard shape, same disclosure as arrow-through-bowed-local", ""),
             approximate=True, dims_note="Bowed shaft as arrow-through-bowed-local, with the standard arrow-left "
                                        "turn branch (R 39.375/27.563 in) grafted on partway up the shaft.",
             variants=[]),
        [(bowed_through_left_arrow(), "mutcd_white", "paint")])
    add(dict(id="word-66-west-only-shield", name="Route shield '66' for the '66 WEST ONLY' sequence",
             category="marking", tags=["word", "route-shield", "guide", "local", "alias"],
             source=src("FHWA MUTCD 11th Edition (2023) + FDOT TEM", "Alias note: the '66 WEST ONLY' pavement "
                        "sequence Lewis observed near the Nutley St 'peanut' reuses route-shield-66, word-west and "
                        "the existing word-only item, painted as 3 separate markings along the lane in that order "
                        "-- see route-shield-66's dims_note; this entry exists only so the sequence is discoverable "
                        "by name and is not a fourth shape.", FDOT_TEM),
             approximate=True, dims_note="Tiny placeholder shape; the real shapes are route-shield-66, word-west "
                                        "and word-only.", variants=[]),
        [(box(0, 0, 0.1, 0.1), "mutcd_white", "thermoplastic")])
    add(dict(id="word-ped-xing", name="Word marking XING / PED (two-line, pedestrian crossing ahead)",
             category="marking", tags=["word", "two-line", "pedestrian", "crossing"],
             source=src("FHWA MUTCD 2009 Edition + SHS", "Section 3B.20 paragraph 05 and paragraph 14 (reading in "
                        "the direction of travel, first word nearest the road user -- here XING, with PED farther "
                        "along the lane, i.e. a driver reads XING then PED approaching a marked/unsignalized "
                        "pedestrian crossing); SHS pages 10-1..10-7 for the elongated alphabet", MUTCD09),
             dims_note="8 ft letters per line, same block alphabet and word_lines() stacking as "
                       "word-express-lanes; order matches the real painted sequence Lewis observed (XING nearer, "
                       "PED farther), not the usual 'PED XING' reading order of the two words together.",
             variants=[]),
        [(word_lines(["XING", "PED"]), "mutcd_white", "thermoplastic")])

    # ---- airport: runway designation, displaced-threshold chevrons and touchdown zone marking (0.3.0)
    # Scope note (see README and docs/SOURCES.md "Runway and touchdown zone markings" section for the full
    # reasoning): AvioWeave Sim currently draws only threshold stripes and the plain designator number/letter for
    # simple visual/non-precision runways; it does NOT yet draw aiming points, touchdown zone marking, full-width
    # threshold stripe counts for wide runways, or displaced-threshold chevrons -- the precision-runway marking
    # set a Dulles-scale runway needs. These items are added here, tagged "experimental", as repeatable catalog
    # shapes (consistent with this project's reuse-first design) rather than one-off sim code, with the
    # expectation that AvioWeave Sim's own renderer may eventually call into this catalog instead of duplicating
    # the geometry; until then they are additive and do not change what Sim draws today.
    rw_desig = src("FAA AC 150/5340-1M Change 1 (2020)", "Paragraph 2.3 (Runway Designation Marking) and Figure "
                   "A-6: numerals and the letters L/C/R are 60 ft tall (63 ft for 6 and 9, per the 'Rule of 69', "
                   "so the visible digit height still reads 60 ft); the number is nearest the threshold with the "
                   "parallel-runway letter placed a short gap below it", AC5340_PDF)
    for num, note in [
        ("1", "Runway 1 (single-digit heading, no leading zero)."),
        ("19", "The reciprocal heading of runway 1 (same physical runway, opposite landing direction)."),
        ("12", "One threshold of a non-parallel runway 12/30."),
        ("30", "The reciprocal threshold of runway 12/30."),
    ]:
        add(dict(id=f"runway-designator-num-{num}", name=f"Runway designation number, {num}", category="airport",
                 tags=["runway-designator", "experimental"], source=rw_desig, approximate=True,
                 dims_note=f"{note} 60 ft numerals (cited), drawn with the catalog's schematic 7-segment digits, "
                           "not the real FAA numeral outline. Kept as its own item (not fused with an L/C/R "
                           "letter) so the item stays under decals' 20 m per-item size cap; a parallel runway "
                           "pairs this with one of the runway-designator-letter-* items placed just below it.",
                 variants=[]),
            [(runway_designator_glyph(num), "mutcd_white", "paint")])
    for lett, note in [
        ("L", "Left designator of a parallel pair, e.g. paired with runway-designator-num-19 for '19L'."),
        ("C", "Center designator of 3+ parallel runways, e.g. paired with runway-designator-num-1 for '1C'."),
        ("R", "Right designator of a parallel pair, e.g. paired with runway-designator-num-1 for '1R'."),
    ]:
        add(dict(id=f"runway-designator-letter-{lett.lower()}", name=f"Runway designation letter, {lett}",
                 category="airport", tags=["runway-designator", "experimental"], source=rw_desig, approximate=True,
                 dims_note=f"{note} 60 ft letter (cited), placed below its number item, not used at all on a "
                           "non-parallel runway (e.g. 12/30).", variants=[]),
            [(runway_designator_glyph(lett), "mutcd_white", "paint")])
    add(dict(id="runway-threshold-stripe", name="Runway threshold marking stripe (single)", category="airport",
             tags=["threshold", "experimental"],
             source=src("FAA AC 150/5340-1M Change 1 (2020)", "Paragraph 2.5 and Table 2-2: for a 150 ft wide "
                        "runway, 8 longitudinal stripes 5.75 ft wide and 150 ft long, spaced 5.75 ft apart, "
                        "symmetric about the centerline, starting 20 ft past the threshold", AC5340_PDF),
             approximate=True,
             dims_note="One stripe of the 150 ft width / 8-stripe case (e.g. a Dulles-scale air-carrier runway); "
                       "modeled at a representative 15 ft base length (stretch_y to the real 150 ft) since 8 "
                       "full-length stripes spanning the full 150 ft runway width would not fit the catalog's "
                       "20 m per-item size cap -- the placer repeats and positions all 8 per Table 2-2. "
                       "AvioWeave Sim's own simpler threshold handling currently assumes a narrower visual "
                       "runway (6 stripes at 75 ft width) -- see the scope note above this block.",
             parametric={"stretch_y": "150 ft real stripe length"}, variants=[]),
        [(threshold_stripe(), "mutcd_white", "paint")])
    add(dict(id="runway-tdzm-bar", name="Runway touchdown zone marking bar (single)", category="airport",
             tags=["touchdown-zone", "tdzm", "experimental"],
             source=src("FAA AC 150/5340-1M Change 1 (2020)", "Paragraph 2.7 (Runway Touchdown Zone Marking) and "
                        "paragraph 2.7.5: symmetric pairs of white rectangular bars in groups of one, two or "
                        "three per side along the runway centerline, each bar 75 ft long x 6 ft wide for a "
                        ">=150 ft wide runway, bars on the same side 5 ft apart, innermost bars 72 ft apart "
                        "across the centerline; placed every 500 ft from the threshold with a 900 ft no-marking "
                        "zone at the runway midpoint (Table 2-3/2-4)", AC5340_PDF),
             approximate=True,
             dims_note="One bar only: modeled at a representative 15 ft base length (stretch_y to the real "
                       "75 ft) since even a single full-length bar at the real 72 ft+ lateral offsets would not "
                       "fit the catalog's 20 m per-item size cap, let alone a whole grouping on both sides. The "
                       "sim/placer repeats this bar to build each grouping: 1, 2 or 3 bars per side (count "
                       "decreasing from 3 nearest the threshold to 1 nearest the runway midpoint), each side's "
                       "innermost bar 36 ft from the centerline and successive bars 11 ft further out (6 ft bar "
                       "+ 5 ft gap), repeated at 500 ft stations per Table 2-3/2-4. The long/thick 'aiming point' "
                       "pair between the 3-bar and 2-bar groupings is a separate marking (paragraph 2.6), not "
                       "this item.", parametric={"stretch_y": "75 ft real bar length"}, variants=[]),
        [(tdzm_bar(), "mutcd_white", "paint")])
    add(dict(id="displaced-threshold-chevron-row", name="Displaced threshold / blast pad chevron row",
             category="airport", tags=["displaced-threshold", "blast-pad", "chevron"],
             source=src("FAA AC 150/5340-1M Change 1 (2020)", "Blast pad/stopway surface markings: yellow chevron "
                        "markings point in the direction of the runway (toward the landing threshold) across a "
                        "blast pad or stopway surface preceding a displaced threshold, distinguishing it from the "
                        "load-bearing runway surface", AC5340_PDF),
             approximate=True,
             dims_note="Row of 5 chevrons, same 12 in stroke / 8 ft width chevron_unit() geometry used for the "
                       "MUTCD gore/channelizing chevron, but in faa_yellow instead of mutcd_white and pointing "
                       "the opposite way (toward +y, the runway/threshold) since blast-pad chevrons point "
                       "traffic toward the usable runway, not away from it as the road gore chevron does; count "
                       "and spacing are our own choice.", variants=[]),
        [(mirror_x(affinity.scale(chevron_row(5), 1, -1, origin=(0, 0))), "faa_yellow", "paint")])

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
    extra_items(add)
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
        "intersection-lane-guide-dotted-white": {
            "color": "mutcd_white", "width_m": n4, "lines": 1, "pattern": [2 * FT, 4 * FT],
            "source": src("FHWA MUTCD 2009 Edition", "Section 3B.08 Extensions Through Intersections or "
                          "Interchanges, paragraph 03: dotted line extension markings (2 ft segments, 2-6 ft "
                          "gaps) used to guide vehicles through an intersection on curved roadways or where "
                          "multiple/offset turn lanes could cause confusion; Figure 3B-13 shows a dotted curve "
                          "keeping two turn lanes from different approaches aligned through the intersection",
                          MUTCD09),
            "note": "Same dash pattern as extension-dotted-white, cited to 3B.08 instead of 3A.06 for this "
                    "specific intersection-guide use. Drawn along whatever curved point list the real "
                    "intersection needs -- every line style here is already drawn along a fitted outline rather "
                    "than as a fixed pixel shape (see line_styles() docstring), the same mechanism the 0.2.0 "
                    "batch used for curved/crossing taxiway-centerline guidance lines, so no new geometry "
                    "support was needed for this curved lane-shift case."},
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
            "channelizing-chevron": 2, "median-nose-hatch": 2, "twltl-opening-hatch": 2, "no-parking-hatch-box": 2,
            "hov-diamond": 2, "yield-line-row-4": 2, "runway-threshold-stripe": 2, "runway-tdzm-bar": 2,
            "displaced-threshold-chevron-row": 2}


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
    lines += ["", "Runway designation numbers (runway-designator-num-*/letter-*), threshold stripes "
              "(runway-threshold-stripe) and touchdown zone marking bars (runway-tdzm-bar) are now in this "
              "catalog, tagged `experimental`: AvioWeave Sim currently draws only a simpler visual/non-precision "
              "threshold+designator for its own runways from FAA NASR data (AC 150/5340-1M); these items cover "
              "the Dulles-scale precision-runway marking set Sim does not yet draw. See docs/SOURCES.md 'Runway "
              "and touchdown zone markings' for the scope decision."]
    return "\n".join(lines) + "\n"


def main():
    cat = build()
    files = {os.path.join(ROOT, "catalog", "catalog.json"): json.dumps(cat, indent=1) + "\n",
             os.path.join(ROOT, "docs", "catalog.svg"): svg_sheet(cat),
             os.path.join(ROOT, "docs", "CATALOG.md"): md_table(cat),
             # docs/ is what GitHub Pages actually publishes (Pages source = /docs, legacy static build, no
             # build step) -- a demo.js import reaching outside docs/ (e.g. '../src/index.js') 404s once
             # deployed even though it works locally when the repo root happens to be served too. Keep self-
             # contained mirrors of the runtime and the catalog data inside docs/ so the published demo can
             # resolve everything without ever crossing the docs/ boundary.
             os.path.join(ROOT, "docs", "catalog", "catalog.json"): json.dumps(cat, indent=1) + "\n"}
    for name in os.listdir(os.path.join(ROOT, "src")):
        if name.endswith(".js"):
            files[os.path.join(ROOT, "docs", "src", name)] = open(os.path.join(ROOT, "src", name)).read()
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
