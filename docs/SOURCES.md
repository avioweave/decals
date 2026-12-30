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

## Approximate items (no single national standard)

Utility covers have no national drawing: manhole (24 in lid in a 32 in frame), water meter box (15 x 22 in lid),
valve box (8 in), storm grate (24 x 36 in) and the blue hydrant marker (4 in raised marker) use common sizes and are
flagged `approximate: true`. The tiedown tee's bar and stem lengths and the ISA blue square (5 ft) are also
assumptions. Replace any of them with a local utility's or airport's drawing when one is available.

The compass calibration pad rose, the helipad markings' overall pad size, the apron/hangar dash-line run lengths,
and the road chevron/hatch/no-parking item sizes are all flagged `approximate: true` for the same reason: each
cited standard fixes stroke widths and dash patterns but leaves the overall size, spacing or count to the site or
to engineering judgment. The Festival of Leaves oak leaf marker (`oak-leaf-marker-local`) is different in kind: it
is not based on any FAA or MUTCD document at all, only a verbal description of a Front Royal, VA municipal
wayfinding decal Lewis photographed; treat it as a placeholder to be redrawn once the real photo is available.

## Textures and code

All textures (paint wear, cast-iron tread and grate normal maps, rust, the demo asphalt) are generated in code by
`src/textures.js`; there are no downloaded textures. The demo page vendors three.js r170 (MIT, `docs/vendor/three-LICENSE`).
