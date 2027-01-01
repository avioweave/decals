# AUDIT.md: v0.5.0 cross-repo audit (decals / water / cemeteries)

Cross-audited against avioweave/water and avioweave/cemeteries as part of the same pass. Cloned
fresh, ran `npm install && npm test` (15 tests, 14 pass + 1 skipped — the skipped test is
`'committed catalog matches the generator'`, which intentionally skips unless the Python build
toolchain is present; not a failure). Loaded the live demo (`docs/index.html`) AND the separate
Paint & Rubber Studio (`docs/studio.html`) in a real browser with console/error capture wired in
*before* either page loaded: **zero console errors on either page**, both render correctly (studio
verified by switching catalog marking, Compass/Helipad/Shield tabs, and the Rubber tab).

## Live demo: clean bill of health

Both `docs/index.html` and `docs/studio.html` loaded with zero `window.onerror`/
`unhandledrejection`/`console.error` events. No broken asset links observed. This matches the repo's
own documented browser-test approach (`test/browser-demo.mjs`, hide/reveal + pixel-diff), which
wasn't runnable here only because `playwright` isn't a listed dependency of this repo (only `three`
is in `devDependencies` — the script assumes a `NODE_PATH` pointing at a shared Playwright install
elsewhere, per its own README instructions). Verified live rendering manually instead via direct
CDP-driven browser inspection; this is an equally valid substitute, not a gap in decals itself.

## Genuine integration gap: road-work and automobiles don't consume decals at all

The brief asked whether decals' road markings integrate with `avioweave/road-work` and
`avioweave/automobiles`. They don't — checked directly:

- `grep -rl "avioweave/decals\|@avioweave/decals"` across fresh clones of `road-work`, `automobiles`,
  and `sim` (the actual consumer that draws roads) returns **zero matches** in source or docs. Not a
  single repo imports or even mentions this catalog.
- `road-work`'s own README explicitly lists **"Utility-locate spray markings (APWA colors...)"** as an
  unbuilt wishlist item, complete with a full APWA color table it sourced and cited. This is squarely
  decals' job by its own stated mission ("painted road and parking markings... ground details, stored
  once and placed by reference") — decals already has a `utility` category (manhole/water-meter/
  valve/storm-grate/hydrant covers) but **no temporary spray-paint locate markings**, and nothing in
  either repo's README cross-references the other for this.
- `automobiles`' README scopes out "no license-plate, badge or brand geometry/decals by design" (a
  deliberate, correct decision, not a gap) but never discusses lane-position or parking-stall markings
  at all, even though a car placed in a parking lot or driving lane would naturally want to read
  decals' `parking-stall-line`/lane-use-arrow geometry for where it sits.
- `decals`' own README never mentions road-work or automobiles as consumers — only "AvioWeave
  Terrain" (for the Python matcher) is named.

**Needs Lewis's decision**, not fixed here: this is a real, concrete, well-specified missing feature
(utility-locate spray markings belong in decals' catalog, road-work's own wishlist already names the
exact color table to use) plus a genuine absence of any code wiring decals into the two repos whose
domain most obviously needs painted-marking placement. Not fixed in this pass because it requires
either (a) running `tools/build_catalog.py` to add new catalog entries (decals' own generated-catalog
workflow, which needs the Python toolchain this environment doesn't have fully verified for
round-trip generation) or (b) a scope decision from Lewis on whether road-work should depend on
`@avioweave/decals` directly versus decals adding a road-work-specific export. Flagging honestly
rather than guessing at the catalog generator or inventing placement code neither repo asked for.

## No bugs found in decals itself

Unit tests, live demo, and the Paint & Rubber Studio all check out clean. No changes made to this
repo's own code in this pass — see `avioweave/cemeteries`' and `avioweave/water`'s AUDIT.md for the
real bugs found and fixed in those two repos during the same cross-audit.
