# Changelog

## 0.1.0 (2026-12-29)

First version (private).

- Catalog of 25 ground details and 13 line styles, drawn in code from MUTCD 2009/2023, FHWA Standard Highway Signs
  and FAA AC 150/5340-1M, AC 150/5300-13B and AC 20-35C dimensions; utility covers flagged approximate.
- three.js runtime: one BatchedMesh per material for decal instances, merged ribbons for line runs, procedural PBR
  presets (paint with wear, cast iron with tread or grate normal maps, wet look).
- Python loader, validator and shape matcher (soft IoU of detector-like renders, rotation/scale search, margin rule),
  plus descriptors and clustering for proposing new shapes.
- Demo page with day/night, wet and wear; node, Python and browser tests.
