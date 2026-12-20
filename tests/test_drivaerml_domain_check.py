"""Domain check for work package E (studies/drivaerml/domain_check.py).

The math tests need nothing. The reproduction test needs the 484 sampled clouds made by
`build_domain_reference.py fetch`; point UQAIS_DRIVAERML_CACHE at that folder. Without it the
reproduction test is skipped, and says so.
"""
import importlib.util
import os
import pathlib
import struct
import tempfile
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("domain_check", ROOT / "studies/drivaerml/domain_check.py")
dc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dc)

# The authors' published isolation scores (ood_score) and nearest-neighbour distances, copied from
# neashton/drivaerml@5d448b2 splits/chamfer_metrics.csv (sha256 6e5b859d...a0d7), CC BY-SA 4.0.
# Picked: run 1; the two cars whose STLs are on this Mac; the highest in-range car; the lowest
# out-of-range car (the two sit 0.07% apart); and the most isolated car.
PUBLISHED = {
    1: (0.008212374523282051, 0.007728395517915487),
    18: (0.00795731134712696, 0.006974077317863703),
    415: (0.007995261810719967, 0.007273777388036251),
    343: (0.008291511796414852, 0.0074286311864852905),
    311: (0.008297530934214592, 0.007552349008619785),
    393: (0.011422020383179188, 0.009425301104784012),
}
REL_TOL = 1e-4  # the gap between the two border cars is 7e-4 relative


def box_triangles(size=(4.0, 2.0, 1.5)):
    x, y, z = size
    c = np.array([[i * x, j * y, k * z] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([t for a, b, cc, d in quads for t in ([c[a], c[b], c[cc]], [c[a], c[cc], c[d]])], np.float64)


def write_binary_stl(path, tri):
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(tri)))
        for t in tri:
            f.write(struct.pack("<12fH", 0, 0, 0, *t.reshape(-1), 0))


class MathTest(unittest.TestCase):
    def test_binary_and_ascii_stl_read_the_same_triangles(self):
        tri = box_triangles()
        with tempfile.TemporaryDirectory() as d:
            b, a = pathlib.Path(d, "b.stl"), pathlib.Path(d, "a.stl")
            write_binary_stl(b, tri)
            a.write_text("solid s\n" + "".join(
                "facet normal 0 0 0\nouter loop\n" + "".join(f"vertex {p[0]} {p[1]} {p[2]}\n" for p in t) +
                "endloop\nendfacet\n" for t in tri) + "endsolid s\n")
            np.testing.assert_array_equal(dc.read_stl(b), tri)
            np.testing.assert_array_equal(dc.read_stl(a), tri)

    def test_sampling_is_repeatable_and_lies_on_the_surface(self):
        tri = box_triangles()
        p = dc.sample_surface(tri, 2000, 7)
        np.testing.assert_array_equal(p, dc.sample_surface(tri, 2000, 7))
        self.assertFalse(np.array_equal(p, dc.sample_surface(tri, 2000, 8)))
        on_face = np.isclose(p, 0, atol=1e-5) | np.isclose(p, [4.0, 2.0, 1.5], atol=1e-5)
        self.assertTrue(on_face.any(axis=1).all())

    def test_chamfer_is_zero_for_the_same_cloud_symmetric_and_equal_to_a_small_shift(self):
        rng = np.random.default_rng(0)
        a = rng.random((500, 3)).astype(np.float32)
        b = rng.random((400, 3)).astype(np.float32)
        self.assertEqual(dc.chamfer_rms(a, a), 0.0)
        self.assertAlmostEqual(dc.chamfer_rms(a, b), dc.chamfer_rms(b, a), places=12)
        grid = np.stack(np.meshgrid(*[np.arange(5.0)] * 3), -1).reshape(-1, 3)
        self.assertAlmostEqual(dc.chamfer_rms(grid, grid + [0.1, 0, 0]), 0.1, places=6)

    def test_score_is_the_mean_of_the_k_nearest_and_skips_the_car_itself(self):
        self.assertAlmostEqual(dc.knn_score([5, 1, 3, 2, 4], 3), 2.0)
        base = np.stack(np.meshgrid(*[np.arange(5.0)] * 3), -1).reshape(-1, 3)
        refs = [base + [s, 0, 0] for s in (0.0, 0.01, 0.02)]
        self.assertAlmostEqual(dc.score_cloud(base, refs, k=1), 0.0)
        self.assertAlmostEqual(dc.score_cloud(base, refs, k=1, skip=0), 0.01, places=6)

    def test_zones_come_from_the_scores_alone(self):
        self.assertEqual(dc.zone(0.0082, 0.0083, 0.0114), dc.LABEL_IN)
        self.assertEqual(dc.zone(0.0083, 0.0083, 0.0114), dc.LABEL_IN)
        self.assertEqual(dc.zone(0.0100, 0.0083, 0.0114), dc.LABEL_BEYOND)
        self.assertEqual(dc.zone(0.0115, 0.0083, 0.0114), dc.LABEL_NA)

    def test_placement_counts_cars_at_or_below(self):
        out = dc.place(0.5, {"train": [0.1, 0.5, 0.9, 1.0]})
        self.assertEqual(out["train"], {"cars": 4, "share_at_or_below": 0.5})


class ReferenceDownloadTest(unittest.TestCase):
    """Download on first use with a SHA-256 check. Uses local file:// URLs, so no network."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)
        self.src = self.dir / "src.npz"
        self.src.write_bytes(b"made-up reference bytes")
        self.url = self.src.as_uri()
        self.good = dc.sha256_file(self.src)
        self.cache = self.dir / "cache"

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_matching_file_is_fetched_once_and_then_read_from_the_cache(self):
        got = dc.fetch_reference(self.url, self.good, self.cache)
        self.assertEqual(got.read_bytes(), self.src.read_bytes())
        self.src.unlink()  # the second call must not need the source
        self.assertEqual(dc.fetch_reference(self.url, self.good, self.cache), got)

    def test_a_wrong_hash_is_refused_and_nothing_is_left_behind(self):
        with self.assertRaisesRegex(ValueError, "refused"):
            dc.fetch_reference(self.url, "0" * 64, self.cache)
        self.assertEqual([p for p in self.cache.rglob("*") if p.is_file()], [])

    def test_a_bad_cached_copy_is_replaced_not_used(self):
        dest = self.cache / dc.REF_TAG / dc.REF_FILE
        dest.parent.mkdir(parents=True)
        dest.write_bytes(b"tampered")
        self.assertEqual(dc.fetch_reference(self.url, self.good, self.cache).read_bytes(), self.src.read_bytes())

    def test_a_local_path_wins_over_the_download(self):
        self.assertEqual(dc.resolve_reference(str(self.src)), (self.src, "local file"))

    def test_the_release_hash_is_pinned(self):
        self.assertRegex(dc.REF_SHA256, "^[0-9a-f]{64}$")
        self.assertIn("/releases/download/drivaerml-domaincheck-ref-v1/", dc.REF_URL)


CACHE = os.environ.get("UQAIS_DRIVAERML_CACHE")


@unittest.skipUnless(CACHE, "set UQAIS_DRIVAERML_CACHE to the folder made by build_domain_reference.py fetch")
class ReproductionTest(unittest.TestCase):
    """Recompute the authors' isolation score for six cars from our own samples of all 484 STLs."""

    @classmethod
    def setUpClass(cls):
        clouds = sorted(pathlib.Path(CACHE, "clouds").glob("run_*.npz"))
        if len(clouds) != 484:
            raise unittest.SkipTest(f"{len(clouds)} of 484 clouds cached")
        z = {int(p.stem[4:]): np.load(p) for p in clouds}
        cls.scale = float(np.median([float(v["bbox_diag"]) for v in z.values()]))
        cls.runs = sorted(z)
        cls.clouds = {r: z[r]["points"] / np.float32(cls.scale) for r in cls.runs}

    def test_isolation_scores_match_the_published_ones(self):
        from scipy.spatial import cKDTree
        trees = {r: cKDTree(c) for r, c in self.clouds.items()}
        for rid, (score, nearest) in PUBLISHED.items():
            with self.subTest(run=rid):
                d = [dc.chamfer_rms(self.clouds[rid], self.clouds[o], trees[rid], trees[o])
                     for o in self.runs if o != rid]
                self.assertLess(abs(dc.knn_score(d) / score - 1), REL_TOL)
                self.assertLess(abs(min(d) / nearest - 1), REL_TOL)


if __name__ == "__main__":
    unittest.main()
