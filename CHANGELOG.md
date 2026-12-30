# Changelog

## 0.2.0 (2026-12-30)

Airport and road markings expansion (private review pass; see PR for every citation).

- Airport: taxiway/taxiway intersection holding position marking (`hold-short-intersection`), compass calibration
  pad rose (`compass-rose-12pt`), hangar apron short-dash guide line (`hangar-door-dash-line`), helipad marking in
  FAA-standard and simplified-civilian variants (`helipad-standard`, `helipad-simplified`).
- New line styles: `runway-edge-white` (36 in continuous runway edge stripe), `apron-edge-dashed-yellow` (15 ft
  dash taxi-lane/tiedown boundary), `apron-boundary-dash-short` (3 ft dash hangar-front boundary), `twltl-yellow`
  (two-way left-turn lane broken+solid yellow pair).
- Road markings: `channelizing-chevron`, `median-nose-hatch`, `twltl-opening-hatch` (MUTCD 11th Ed. 2023 Section
  3B.25 chevron/diagonal markings), `no-parking-hatch-box` (cross-hatched no-parking zone), and
  `oak-leaf-marker-local` (a best-effort, explicitly non-standard Front Royal, VA Festival of Leaves wayfinding
  decal).
- Schema: line style `width_m` maximum raised from 0.7 m to 1.0 m to admit the 36 in runway edge stripe.
- Taxi guidance lines (single/parallel/crossing curves) are documented as reuse of the existing
  `taxiway-centerline` line style with arbitrary point lists, not new fixed shapes.
- Runway designation numbers and runway centerline/threshold/aiming-point markings remain out of scope: AvioWeave
  Sim already draws them.

## 0.1.0 (2026-12-29)

First version (private).

- Catalog of 25 ground details and 13 line styles, drawn in code from MUTCD 2009/2023, FHWA Standard Highway Signs
  and FAA AC 150/5340-1M, AC 150/5300-13B and AC 20-35C dimensions; utility covers flagged approximate.
- three.js runtime: one BatchedMesh per material for decal instances, merged ribbons for line runs, procedural PBR
  presets (paint with wear, cast iron with tread or grate normal maps, wet look).
- Python loader, validator and shape matcher (soft IoU of detector-like renders, rotation/scale search, margin rule),
  plus descriptors and clustering for proposing new shapes.
- Demo page with day/night, wet and wear; node, Python and browser tests.
