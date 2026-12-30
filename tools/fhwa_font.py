"""Extract real glyph outlines from the vendored FHWA Standard Alphabets font files.

The fonts (assets/fonts/HighwayGothicFamilyD.otf, HighwayGothicFamilyEMod.otf) are Barry Stock's
"Highway Gothic Family FHWA" fonts, built directly from FHWA's own DXF vector data for the Standard
Alphabets for Highway Signs and Pavement Markings, Series D and Series E (Modified). License: Public
Domain (see docs/SOURCES.md for the full chain of custody and checksums).

This module turns a glyph's outline (CFF cubic Bezier contours, read via fontTools) into a shapely
Polygon in the font's own design units, using a generic nonzero-winding nesting test (classifies each
contour as fill or hole by point-in-polygon containment rather than assuming a particular winding
direction), so callers never have to special-case the font's contour orientation convention.
"""
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from shapely.geometry import Polygon
from shapely.ops import unary_union


def _flatten_cubic(p0, p1, p2, p3, n=12):
    pts = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        x = mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0]
        y = mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]
        pts.append((x, y))
    return pts


def _flatten_quad(p0, c, p1, n=10):
    pts = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1 - t
        x = mt * mt * p0[0] + 2 * mt * t * c[0] + t * t * p1[0]
        y = mt * mt * p0[1] + 2 * mt * t * c[1] + t * t * p1[1]
        pts.append((x, y))
    return pts


def _nonzero_polygon(contours):
    """Build one Polygon (with holes) from raw point-list contours, classifying fill vs. hole by
    nesting depth (how many larger contours contain it) rather than assuming a winding convention."""
    raw = []
    for c in contours:
        if len(c) < 3:
            continue
        p = Polygon(c)
        if not p.is_valid:
            p = p.buffer(0)
        if not p.is_empty and p.area > 1e-6:
            raw.append(p)
    if not raw:
        return Polygon()
    n = len(raw)
    reps = [p.representative_point() for p in raw]
    depth = [0] * n
    for i in range(n):
        for j in range(n):
            if i != j and raw[j].area > raw[i].area and raw[j].contains(reps[i]):
                depth[i] += 1
    adds = [raw[i] for i in range(n) if depth[i] % 2 == 0]
    subs = [raw[i] for i in range(n) if depth[i] % 2 == 1]
    g = unary_union(adds) if adds else Polygon()
    if subs:
        g = g.difference(unary_union(subs))
    return g


class FhwaFont:
    """A loaded FHWA Standard Alphabets font, with glyph outlines extracted to shapely Polygons."""

    def __init__(self, path):
        self.path = path
        self.font = TTFont(path)
        self.upm = self.font["head"].unitsPerEm
        self.cap_height = getattr(self.font["OS/2"], "sCapHeight", None) or round(self.upm * 0.8)
        self.cmap = self.font.getBestCmap()
        self.glyphset = self.font.getGlyphSet()
        self.hmtx = self.font["hmtx"]
        self._poly_cache = {}

    def _contours(self, ch):
        gname = self.cmap.get(ord(ch))
        if gname is None:
            raise KeyError(f"{self.path}: no glyph for {ch!r}")
        pen = RecordingPen()
        self.glyphset[gname].draw(pen)
        contours, cur = [], []
        for op, args in pen.value:
            if op == "moveTo":
                cur = [args[0]]
            elif op == "lineTo":
                cur.append(args[0])
            elif op == "curveTo":
                p0 = cur[-1]
                p1, p2, p3 = args
                cur.extend(_flatten_cubic(p0, p1, p2, p3))
            elif op == "qCurveTo":
                p0 = cur[-1]
                *offs, last = args
                if last is None:
                    last = p0
                pts = [p0] + list(offs) + [last]
                cur_pt = p0
                for i in range(len(pts) - 2):
                    c = pts[i + 1]
                    nxt = pts[i + 2]
                    end = nxt if i + 2 == len(pts) - 1 else ((c[0] + nxt[0]) / 2, (c[1] + nxt[1]) / 2)
                    cur.extend(_flatten_quad(cur_pt, c, end))
                    cur_pt = end
            elif op in ("closePath", "endPath"):
                if len(cur) >= 3:
                    contours.append(cur)
                cur = []
        return contours, gname

    def glyph_polygon(self, ch):
        if ch not in self._poly_cache:
            contours, gname = self._contours(ch)
            self._poly_cache[ch] = (_nonzero_polygon(contours), gname)
        return self._poly_cache[ch]

    def advance_units(self, ch):
        if ch == " ":
            return self.cap_height * 0.55
        _, gname = self.glyph_polygon(ch)
        return self.hmtx[gname][0]
