"""Python side: catalog validation and the shape matcher terrain uses.  run: python -m unittest discover -s tests"""
import copy
import unittest

import numpy as np

from avioweave_decals.match import _blur
from avioweave_decals import cluster, describe, load_catalog, match, principal_bearing, rasterize, validate

CAT = load_catalog()
# the bicycle symbol (3 x 6 px) and a yield triangle (2 x 3 px) cannot be told from a blob at 0.3 m, nor can the
# triangle's direction be read; both need <= 0.15 m imagery
SYMBOLS_03 = ["arrow-through", "arrow-left", "arrow-right", "arrow-through-left", "arrow-through-right",
              "arrow-uturn-left", "word-stop", "word-only", "isa-blue-box", "tiedown-tee"]
SYMBOLS = ["arrow-through", "arrow-left", "arrow-right", "arrow-through-left", "arrow-through-right",
           "arrow-uturn-left", "word-stop", "word-only", "isa-blue-box", "bike-symbol", "tiedown-tee",
           "yield-triangle"]


class CatalogTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate(CAT), [])

    def test_rejects_bad(self):
        bad = copy.deepcopy({k: v for k, v in CAT.items() if k != "_by_id"})
        bad["items"][0]["layers"][0]["material"] = "gold"
        self.assertTrue(any("unknown material" in e for e in validate(bad)))

    def test_raster_area(self):
        for it in CAT["items"]:
            a = rasterize(it, 0.02, 0)
            area = a.sum() * 0.02 ** 2
            union = max(L["area_m2"] for L in it["layers"])
            self.assertGreater(area, union * 0.9, it["id"])


class MatchTests(unittest.TestCase):
    def test_self_match_at_naip_resolution(self):
        """Each symbol, rendered at 0.3 m with a rotation, comes back as itself with the right bearing."""
        rng = np.random.default_rng(1)
        for cid in SYMBOLS_03:
            b = float(rng.uniform(0, 360))
            # what a detector sees: blurred coverage above 0.2 (thin strokes become about a pixel wide)
            m = _blur(rasterize(CAT["_by_id"][cid], 0.3, b, layers=[0]), 0.7) > 0.2
            r = match(m, 0.3, CAT, candidates=SYMBOLS)
            self.assertTrue(r[0]["matched"], cid)
            self.assertEqual(r[0]["catalog_id"], cid)
            sym = CAT["_by_id"][cid].get("symmetry", 1) or 360
            span = 360 / sym
            d = abs((r[0]["rotation_deg"] - b + span / 2) % span - span / 2)
            self.assertLess(d, 15, cid)

    def test_bearing_hint_and_scale(self):
        it = CAT["_by_id"]["arrow-left"]
        m = rasterize(it, 0.15, 200, scale=0.67) > 0.4
        r = match(m, 0.15, CAT, candidates=SYMBOLS, bearing_hint=20)
        self.assertEqual(r[0]["catalog_id"], "arrow-left")
        self.assertEqual(r[0]["scale"], 0.67)

    def test_noise_blob_does_not_match(self):
        rng = np.random.default_rng(3)
        m = rng.random((12, 12)) > 0.55
        r = match(m, 0.3, CAT, candidates=SYMBOLS)
        self.assertFalse(any(x["matched"] for x in r))

    def test_bike_at_15cm(self):
        m = rasterize(CAT["_by_id"]["bike-symbol"], 0.15, 80) > 0.35
        r = match(m, 0.15, CAT, candidates=SYMBOLS)
        self.assertEqual(r[0]["catalog_id"], "bike-symbol")

    def test_principal_bearing(self):
        m = rasterize(CAT["_by_id"]["parking-stall-line"], 0.1, 60) > 0.3
        b, e = principal_bearing(m)
        self.assertLess(abs(b - 60), 3)
        self.assertGreater(e, 5)

    def test_cluster_groups_same_shape(self):
        unknown = {"id": "x", "size_m": [1.2, 1.2], "layers": [{"path": "M-0.6 -0.6 L0.6 -0.6 L0 0.6 Z"}]}
        descs = [describe(rasterize(unknown, 0.1, b) > 0.4, 0.1) for b in (0, 33, 90, 200)]
        descs += [describe(rasterize(CAT["_by_id"]["stop-bar"], 0.1, b) > 0.4, 0.1) for b in (10, 50)]
        groups = cluster(descs)
        self.assertEqual(sorted(len(g) for g in groups), [2, 4])


if __name__ == "__main__":
    unittest.main()
