# Sources

Every shape in `catalog/catalog.json` is drawn in code (`tools/build_catalog.py`) from published dimensions. Nothing
is traced from a drawing, a photo or another project's artwork, and no font is used (word markings are our own
simplified block letters). The per-item `source` field names the exact section; this page groups them.

## Shape specifications

| Source | Who publishes it | License / status | Used for | How verified |
|---|---|---|---|---|
| [MUTCD 2009 Edition, Part 3](https://mutcd.fhwa.dot.gov/htm/2009/part3/part3b.htm) (Sections 3A.06, 3B.16, 3B.18, 3B.19, 3B.20; Figures 3B-19, 3B-21, 3B-22, 3B-24) | US DOT Federal Highway Administration | US government work, public domain (17 U.S.C. 105) | line widths and dash patterns, stop lines, yield triangles, crosswalks, parking stall color, word marking height, arrows, ISA marking | Section text read on the FHWA site (2026-12-29); numbers quoted in each item's `source.where` |
| [Standard Highway Signs and Markings, Pavement Markings chapter](https://mutcd.fhwa.dot.gov/SHSe/pavement.pdf) (pages 10-1 to 10-22) | FHWA | public domain | arrow detail drawings (lengths, radii), elongated alphabet proportions, bicycle symbol size, ISA symbol size and stroke | PDF downloaded from FHWA; labeled dimensions used directly; head widths and branch heights read from the 1 ft drawing grid (about +-3 in), marked in `dims_note` |
| [MUTCD 11th Edition (2023)](https://mutcd.fhwa.dot.gov/kno_11th_Edition.htm) | FHWA | public domain | the U-turn lane-use arrow exists as a standard symbol | existence only; our U-turn dimensions reuse the 2009 turn-arrow parts and are flagged approximate |
| [MUTCD 2009 Part 9, Section 9C.04](https://mutcd.fhwa.dot.gov/htm/2009/part9/part9c.htm) | FHWA | public domain | bicycle lane symbol | cited with SHS page 10-16 |
| [FAA AC 150/5340-1M Change 1, Standards for Airport Markings (2020)](https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5340-1) | FAA | US government work, public domain | runway holding position marking (Pattern A, 12 in or reduced 6 in), taxiway/taxiway intersection holding position marking, taxiway centerline and edge line styles, runway edge stripe, apron edge dashed marking, hangar-front short-dash guide line | paragraphs 3.3.4.1 and 4.2.5.1 and Figure A-13 read in the FAA PDF; runway/taxiway edge and non-movement boundary dash figures cross-checked against the FAA AIM (chap. 2, section 3) |
| [FAA Aeronautical Information Manual (AIM), Chapter 2 Section 3, Airport Marking Aids and Signs](https://faa.gov/air_traffic/publications/atpubs/aip_html/chap2_section_3.html) | FAA | US government work, public domain | taxiway/taxiway intersection holding position marking (single dashed line, 1 ft wide, 3 ft dash/gap), taxiway edge dashed marking (15 ft dash / 25 ft gap) | text read on the FAA AIM page (2026-12-30) |
| [FAA AC 150/5300-13B Change 1, Airport Design (2024)](https://www.faa.gov/airports/resources/advisory_circulars/index.cfm/go/document.current/documentNumber/150_5300-13) | FAA | public domain | tiedown tee: 6 in yellow stripes, wing anchors at least half a wingspan apart (Appendix E, E.2.3.2); compass calibration pad radial markings every 30 degrees (Section 6.9, Figure 6-2) | text read in the FAA PDF; bar and stem lengths, and the compass pad diameter, are our assumption, flagged approximate |
| [FAA AC 20-35C, Tiedown Sense (1983)](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_20-35C.pdf) | FAA | public domain | tiedown anchor casting (10 in), white or yellow paint | text read in the FAA PDF; the 3 ft painted ring is assumed |
| [FAA AC 150/5390-2D, Heliport Design (2023)](https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_150_5390_2D_Heliports.pdf) + [EB 105A, Vertiport Design (2024)](https://www.faa.gov/airports/engineering/engineering_briefs/eb_105a_vertiports) | FAA | public domain | helipad marking: TLOF perimeter (12 in solid white), FATO perimeter (12 in dashed white, 5 ft/5-6 ft), Touchdown/Positioning Circle (yellow, inner diameter 1/2 D, 18 in wide), hospital TLOF marked with an H in a white cross | text read in the FAA PDF; the overall pad size (assumed D = 30 ft) and the H's proportions are ours, flagged approximate; the simplified civilian variant (ring + cross only, no dashes/H) is documented common practice, not in the AC itself |
| [FHWA MUTCD 11th Edition (2023), Part 3 Markings](https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/Part3.pdf) | FHWA | US government work, public domain | two-way left-turn lane marking (Section 3B.05), chevron and diagonal markings for gore/neutral areas, channelizing island noses and no-parking cross-hatch zones (Section 3B.25) | section text read via FHWA and state-DOT MUTCD mirrors that reproduce the federal wording verbatim (2026-12-30); stroke widths (12/8/4 in) and the "shall be white, point toward traffic" rule are quoted, spacing/box size/count are our own choice where MUTCD leaves it to engineering judgment |
| 23 CFR 655 Subpart F (FHWA color specifications) | FHWA | public domain | names the governing color limits; our sRGB values are display approximations | not colorimetric, said so in `colors.*.note` |
| [FHWA MUTCD 2009 Edition, Section 3B.08](https://mutcd.fhwa.dot.gov/htm/2009/part3/part3b.htm) | FHWA | public domain | `intersection-lane-guide-dotted-white` line style (dotted line extensions guiding turn lanes through an intersection on curved roadways) | section text and Figure 3B-13 read on the FHWA site (2026-12-30) |
| [FHWA MUTCD 2009 Edition, Section 3D.01](https://mutcd.fhwa.dot.gov/htm/2009/part3/part3d.htm) | FHWA | public domain | `hov-diamond` HOV preferential-lane diamond symbol (2.5 x 12 ft, 6 in lines) | section text read on the FHWA site (2026-12-30) |
| [FHWA MUTCD 11th Edition (2023), Part 3](https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/Part3.pdf) Sections 3B.21/3B.22 | FHWA | public domain | multi-line pavement word messages (`word-express-lanes`, `word-ped-xing`), the `lane-restriction-arrow-only-combo` documentation entry, and the pavement route-shield option (`route-shield-495`, `route-shield-66`) | section text cross-checked against state-DOT MUTCD mirrors and buildspec.codes' MUTCD 11th Ed. reproduction (2026-12-30) |
| [FHWA Standard Highway Signs Publication, 2024 Edition Release 5, Guide Signs sheet](https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/pdf/2024_SHS_Release_5-Guide_Signs.pdf) plus its [Appendix B4 dimension-description key](https://mutcd.fhwa.dot.gov/kno-shs_2024-release-status/pdf/2024_SHS_Release_5-Appendix_B4-Guide_Signs_Dimension_Descriptions.pdf), sign designation **M1-1 "Interstate Route"** | FHWA | US government work, public domain | `route-shield-495` and `route-shield-66`'s upper-red/lower-blue band-height ratio, white border/dividing-line width, and the LEGEND/BORDER=white, UPPER SECTION=red, LOWER SECTION=blue color callout | PDF dimension table read directly (2026-12-30): for the 1-2 digit, square M1-1 (A = 24/36/48 in) the dividing line sits C = 6.5/9.75/13 in from the top -- a constant C/A = 13/48 (~27.1%) -- and the border/divider stroke B = 0.5/0.75/1 in, a constant B/A = 1/48 (~2.1%); both ratios are reused in `route_shield()` (`tools/build_catalog.py`), replacing an earlier freehand guess of an even one-third red band with no border/dividing-line stroke at all. The exact cut-corner keystone spline (FHWA's own "point of curvature"/corner-radius construction, e.g. G = 15 in of A = 24 in) is still **not** reproduced -- the outline remains our own simplified pointed-base pentagon, not traced from the sign artwork; flagged in the item's `dims_note`. |
| [Florida DOT Traffic Engineering Manual, Chapter 4 Markings](https://fdotwww.blob.core.windows.net/sitefinity/docs/default-source/traffic/trafficservices/studies/tem/tem-2023/chapter-4-markings.pdf) + Texas TMUTCD Section 3B.22 | State DOTs, implementing the MUTCD 3B.22 option | state-agency published guidance, not a federal public-domain text in its own right | route-shield pavement marking length (15-20 ft), lane-center alignment, and the shield/direction/ONLY sequencing and spacing (`word-north`, `word-south`, `word-west`) that MUTCD itself leaves to engineering judgment | PDF text read directly (2026-12-30) |
| [FAA AC 150/5340-1M Change 1 PDF, Standards for Airport Markings (2020)](https://www.faa.gov/documentLibrary/media/Advisory_Circular/150-5340-1M-Chg-1-Airport-Markings.pdf) | FAA | US government work, public domain | runway designation numerals/letters (paragraph 2.3, Figure A-6), threshold stripe count/spacing (paragraph 2.5, Table 2-2), touchdown zone marking bar dimensions and grouping layout (paragraph 2.7, Table 2-3/2-4), displaced-threshold/blast-pad chevrons | PDF text read directly (2026-12-30); used for `runway-designator-num-*`/`runway-designator-letter-*`, `runway-threshold-stripe`, `runway-tdzm-bar`, `displaced-threshold-chevron-row` |

## Runway and touchdown zone markings (0.3.0 scope decision)

AvioWeave Sim's own renderer (see `avioweave-sim/web/js/airport.js` and `docs/AIRPORT.md`) already draws a plain
runway designator number/letter and threshold stripes for a visual/non-precision runway straight from FAA NASR
data, and its own docs explicitly list aiming points, edge stripes, touchdown zone markings and hold-short lines
as "not drawn" for the pilot airport it currently models. Lewis's prior-batch README note ("runway designation
numbers and runway markings are not here: AvioWeave Sim already draws them") was accurate only for that simple
case. A Dulles-scale precision runway needs the full FAA AC 150/5340-1M Table 2-1 marking scheme (designation,
centerline, threshold, aiming point, touchdown zone, edge markings), most of which neither Sim nor decals has
today.

Decision: add the missing pieces to **decals**, not as one-off Sim code, because (a) they are literally painted
ground markings with cited FAA dimensions, which is exactly decals' scope, (b) the touchdown zone marking in
particular is a repeated, standardized shape (a single bar type, reused 1-3 times per side per grouping, 5-6
times along the runway) that fits decals' "few shapes, reused widely" design far better than bespoke per-runway
geometry in Sim, and (c) nothing here changes what Sim draws today -- the new items are additive and tagged
`experimental`, and Sim's renderer is free to call into this catalog later instead of re-deriving the geometry.
The alternative (leave the gap undocumented, or silently add full runway markings to Sim without discussion)
seemed worse than making the judgment call explicit here and flagging the result `experimental` for Lewis to
confirm or redirect.

The full-width composition of these markings (a 150 ft-long threshold stripe, or a touchdown zone grouping
spanning 116+ ft across both sides of the runway) would exceed decals' 20 m per-item `size_m` cap, so
`runway-threshold-stripe` and `runway-tdzm-bar` are modeled as a single stripe/bar at a representative 15 ft base
length with a `stretch_y` parametric to the real 150 ft / 75 ft -- the same convention `parking-stall-line`
already uses for a marking longer than one item can hold. The placer repeats and positions each one per the
cited FAA tables; full layout parameters (lateral offsets, bar counts per grouping, spacing) are written out in
each item's `dims_note` rather than baked into the geometry.

## Approximate items (no single national standard)

Utility covers have no national drawing: manhole (24 in lid in a 32 in frame), water meter box (15 x 22 in lid),
valve box (8 in), storm grate (24 x 36 in) and the blue hydrant marker (4 in raised marker) use common sizes and are
flagged `approximate: true`. The tiedown tee's bar and stem lengths and the ISA blue square (5 ft) are also
assumptions. Replace any of them with a local utility's or airport's drawing when one is available.

The route-shield items' exact cut-corner keystone outline (the M1-1 sign's curved "point of curvature" corner
construction -- see the M1-1 row above), the bowed-stalk arrow variants' bow amount, the yield-line-row-4 lane
width/tooth count, and the runway-designator/threshold-stripe/tdzm-bar items' representative base length (before
`stretch_y`) are likewise flagged `approximate: true`: each cites a real stroke width, minimum size, spacing or
(for the route shields) an exact published ratio for the parts we did reproduce (band height, border/divider
width, colors), but leaves the rest of the composition to our own choice where the standard (or, for the Nutley
St items, the absence of any standard) does not fix it.

## Pavement word-lettering font: a known simplification, not FHWA Series D/E

`word()`/`word_lines()` in `tools/build_catalog.py` draw every pavement word marking (`word-stop`, `word-only`,
`word-express-lanes`, the route-shield numerals, etc.) with our own hand-built block letters: straight strokes
and simple curves sized to the cited letter height (8 ft for most words, scaled down inside `route_shield()`),
never traced from, or built against the control points of, any real typeface. The actual governing standard for
pavement word and symbol markings is **MUTCD Section 3B.11 ("Word and Symbol Markings") / 3B.20**, which calls
for letters and numerals conforming to the FHWA **"Standard Alphabets for Highway Signs and Pavement Markings"**
-- in practice **Series D or Series E (Modified)** sized and elongated per the SHS pavement-marking pages (the
same `docs/SOURCES.md` SHS pavement-markings citation above gives the elongated-alphabet proportions we *did*
use for letter height/stroke width, but not the actual Series D/E letterform shapes).

Our glyphs (`letter()`/`digit()` in `tools/build_catalog.py`) are a deliberately schematic look-alike, not a
reproduction of those FHWA letterforms -- the digits in particular are drawn as a 7-segment display, a shape
FHWA's Standard Alphabets do not use at all. Every word-marking item's `dims_note`/`source.where` cites the real
height/stroke-width figures faithfully, but none of them should be read as claiming MUTCD-exact letterform
geometry; this paragraph is that disclosure.

What exact compliance would take: FHWA publishes the Standard Alphabets as a free, public-domain vector font
(outline drawings for Series B through Series F, available from FHWA's own site and mirrored by several state
DOTs), so the honest fix is to source that published outline data and either vectorize the real glyph paths into
`tools/build_catalog.py` or render the letters via an actual Series D/E font file at build time, rather than
reusing this project's own freehand strokes.

The compass calibration pad rose, the helipad markings' overall pad size, the apron/hangar dash-line run lengths,
and the road chevron/hatch/no-parking item sizes are all flagged `approximate: true` for the same reason: each
cited standard fixes stroke widths and dash patterns but leaves the overall size, spacing or count to the site or
to engineering judgment. The Festival of Leaves oak leaf marker (`oak-leaf-marker-local`) is different in kind: it
is not based on any FAA or MUTCD document at all, only a verbal description of a Front Royal, VA municipal
wayfinding decal Lewis photographed; treat it as a placeholder to be redrawn once the real photo is available.

## Textures and code

All textures (paint wear, cast-iron tread and grate normal maps, rust, the demo asphalt) are generated in code by
`src/textures.js`; there are no downloaded textures. The demo page vendors three.js r170 (MIT, `docs/vendor/three-LICENSE`).
