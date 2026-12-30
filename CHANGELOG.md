# Changelog

## 0.3.0 (2026-12-30)

Second road/airport markings batch: express lanes, HOV, route shields, Dulles-scale touchdown zone markings,
Nutley St 'peanut' roundabout (private review pass; see PR for every citation). Branched from main (0.1.0), not
from the still-unmerged 0.2.0 "Airport and road markings expansion" PR, so this batch does not depend on it.

- Road: `word-express-lanes` (two-line EXPRESS/LANES), `hov-diamond` (MUTCD 3D.01 HOV diamond), `route-shield-495`
  and `route-shield-66` (pavement Interstate-style route shields, parametric by route number in code),
  `word-north`/`word-south`/`word-west` (cardinal-direction words for the shield+direction+ONLY guide sequence),
  `yield-line-row-4` (4-tooth shark's-teeth yield line row), `arrow-through-bowed-local` and
  `arrow-through-left-bowed-local` (the Nutley St 'peanut' roundabout's non-standard bowed-stalk arrow variants,
  flagged local/non-standard like the 0.2.0 oak leaf marker), `word-ped-xing` (two-line XING/PED pedestrian
  crossing text, in the real painted reading order), `lane-restriction-arrow-only-combo` and
  `word-66-west-only-shield` (documentation-only placeholder entries recording the arrow+ONLY and
  shield+direction+ONLY sequencing conventions so a detector/placer does not invent fused shapes).
- New line style: `intersection-lane-guide-dotted-white` (MUTCD 3B.08 dotted line extension, for the curved
  lane-shift guide boxes at intersections -- reuses the same "drawn along a fitted outline" mechanism every line
  style here already has; no new curve-geometry support was needed).
- Airport (judgment call, documented fully in docs/SOURCES.md "Runway and touchdown zone markings"): added
  `runway-designator-num-*` / `runway-designator-letter-*` (runway heading numerals and L/C/R parallel-runway
  letters), `runway-threshold-stripe` and `runway-tdzm-bar` (single-stripe/single-bar catalog items, stretched
  and repeated by the placer per FAA AC 150/5340-1M Table 2-2/2-3/2-4, since the full-width composition would
  exceed decals' 20 m per-item size cap), and `displaced-threshold-chevron-row` (blast-pad chevrons). All tagged
  `experimental`: AvioWeave Sim draws only a simpler threshold+designator for visual/non-precision runways today
  and does not yet draw touchdown zone markings, aiming points or displaced-threshold chevrons; these items are
  additive, do not change what Sim currently draws, and are offered for Sim to eventually call into instead of
  duplicating the geometry.
- New color `shield_red` for the route-shield band.
- `word()`/`letter()` extended with digits (schematic 7-segment numerals, `digit()`), more letters (A, C, D, E,
  G, H, I, R, U, V, W, X) and a new `word_lines()` helper for stacked multi-line pavement word messages.
- Schema/version: catalog bumped to 0.3.0; no schema field changes were needed (every new line style here fits
  the existing width_m 0.05-0.7 m range already in main).

## 0.1.0 (2026-12-29)

First version (private).

- Catalog of 25 ground details and 13 line styles, drawn in code from MUTCD 2009/2023, FHWA Standard Highway Signs
  and FAA AC 150/5340-1M, AC 150/5300-13B and AC 20-35C dimensions; utility covers flagged approximate.
- three.js runtime: one BatchedMesh per material for decal instances, merged ribbons for line runs, procedural PBR
  presets (paint with wear, cast iron with tread or grate normal maps, wet look).
- Python loader, validator and shape matcher (soft IoU of detector-like renders, rotation/scale search, margin rule),
  plus descriptors and clustering for proposing new shapes.
- Demo page with day/night, wet and wear; node, Python and browser tests.
